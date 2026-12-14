#!/usr/bin/env python3
"""check_orphans.py - a page nobody links to is a page nobody finds.

Walks every index.html in the tree, reads the <a href> links in each one, and reports any page
that no other page links to. The home page is the root and is exempt. Routes a script builds at
runtime are listed one by one in RUNTIME, with the reason, so a new orphan cannot hide behind them.

Two different defects, both reported:
  ORPHAN   a page on disk that no page links to
  UNSITEMAP a page on disk that the sitemap does not list (a reader who lands on it from Google
            tomorrow will not find it again, and a sitemap rebuild will drop it silently)

Known cases live in build/known_orphans.txt, one per line: path<TAB>reason. A page that stops
being broken is reported too, so the list cannot quietly grow stale.

  python3 build/check_orphans.py
  python3 build/check_orphans.py --baseline build/known_orphans.txt

Exit 0 = every page is linked and listed. Exit 1 = at least one orphan or unlisted page.
"""
import argparse
import glob
import os
import re
import sys
from urllib.parse import urljoin, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HREF = re.compile(r'<a\s[^>]*href="([^"]+)"', re.I)

# Routes a script builds at runtime: the link exists in the page a browser renders, not in the
# bytes. Named one by one, never as a wildcard.
RUNTIME = {
    '/community/article/': 'linked as /community/article/?id=… by a script',
    '/community/discussion/': 'linked as /community/discussion/?id=… by a script',
}


def pages():
    out = {}
    for p in glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith(('node_modules', '.git', '_shots')):
            continue
        url = '/' + rel[:-len('index.html')]
        out[url] = p
    return out


def is_redirect_stub(path):
    """A redirect stub is unlinked and unlisted on purpose: it carries a meta refresh to the page
    that replaced it and asks not to be indexed. That is a correct page, not an orphan."""
    html = open(path, encoding='utf-8', errors='replace').read()
    return ('http-equiv="refresh"' in html.lower() or 'http-equiv=refresh' in html.lower()) \
        and 'noindex' in html.lower()


def rendered_links(url, port):
    """What the visitor's DOM holds, not what the server sent. Half this site builds its links in
    JavaScript (the home page draws 16 site cards from DATA.sites after load), so a gate that reads
    the bytes sees a different page from the reader."""
    import subprocess
    r = subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox',
                        '--virtual-time-budget=2500', '--dump-dom',
                        'http://127.0.0.1:%d%s' % (port, url)],
                       capture_output=True, text=True)
    return set(HREF.findall(r.stdout))


def inbound_rendered(all_pages, candidates):
    """Render only the pages that could plausibly link to a candidate: those whose source mentions
    the candidate's slug. Rendering all 293 pages takes minutes; rendering the handful that name the
    page takes seconds, and it answers the same question for the pages that matter."""
    import subprocess, time as _t
    port = 8792
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port)], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _t.sleep(1)
    found = {c: set() for c in candidates}
    try:
        for cand in candidates:
            slug = cand.strip('/').split('/')[-1]
            for url, path in all_pages.items():
                if url == cand:
                    continue
                try:
                    src = open(path, encoding='utf-8', errors='replace').read()
                except OSError:
                    continue
                if slug not in src:
                    continue
                for h in rendered_links(url, port):
                    if h.startswith(('http', 'mailto:', 'javascript:', 'tel:', 'data:')):
                        continue
                    tgt = urlparse(urljoin(url, h)).path
                    if not tgt.endswith('/'):
                        tgt += '/'
                    if tgt == cand:
                        found[cand].add(url)
    finally:
        srv.terminate()
    return found


def inbound(all_pages):
    links = {u: set() for u in all_pages}
    for url, path in all_pages.items():
        html = open(path, encoding='utf-8', errors='replace').read()
        for h in set(HREF.findall(html)):
            if h.startswith(('http', 'mailto:', 'javascript:', 'tel:', 'data:')):
                continue
            tgt = urlparse(urljoin(url, h)).path
            if not tgt.endswith('/'):
                tgt += '/'
            if tgt in links and tgt != url:
                links[tgt].add(url)
    return links


def sitemap_urls():
    path = os.path.join(ROOT, 'sitemap.xml')
    if not os.path.exists(path):
        return None
    return set(re.findall(r'<loc>([^<]+)</loc>', open(path, encoding='utf-8').read()))


def load_baseline(path):
    known = {}
    if not path or not os.path.exists(path):
        return known
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) >= 2:
            known[parts[0]] = parts[1]
    return known


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baseline', default='build/known_orphans.txt')
    ap.add_argument('--render', action='store_true', help='read the DOM after JavaScript, not the bytes')
    a = ap.parse_args()
    known = load_baseline(os.path.join(ROOT, a.baseline) if not os.path.isabs(a.baseline) else a.baseline)

    all_pages = pages()
    links = inbound(all_pages)
    site = sitemap_urls()
    base = 'https://per-ankh-egypt.vercel.app'

    orphans, unlisted = [], []
    for url in sorted(all_pages):
        if url == '/':
            continue
        if is_redirect_stub(all_pages[url]):
            continue
        if not links[url] and url not in RUNTIME:
            orphans.append(url)
        if site is not None and (base + url) not in site:
            unlisted.append(url)

    if a.render and orphans:
        rendered = inbound_rendered(all_pages, orphans)
        still = []
        for url in orphans:
            if rendered.get(url):
                print('LINKED-BY-SCRIPT %-44s linked from %s' % (url, ', '.join(sorted(rendered[url])[:3])))
            else:
                still.append(url)
        orphans = still

    bad = 0
    for url in orphans:
        if url in known:
            print('KNOWN  orphan %-52s %s' % (url, known[url]))
        else:
            print('FAIL   orphan %-52s no page links here' % url)
            bad += 1
    for url in unlisted:
        if url in known:
            print('KNOWN  unsitemap %-49s %s' % (url, known[url]))
        else:
            print('FAIL   unsitemap %-49s not in sitemap.xml' % url)
            bad += 1
    for url in known:
        if url not in orphans and url not in unlisted:
            print('STALE  %-52s in the baseline but no longer broken' % url)
    print('%d pages, %d orphan(s), %d missing from the sitemap, %d problem(s), %d baselined'
          % (len(all_pages), len(orphans), len(unlisted), bad, len(known)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
