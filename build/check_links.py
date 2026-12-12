#!/usr/bin/env python3
"""Link and asset guard for the whole site.

    python3 build/check_links.py              # offline: internal links, anchors, assets, canonical, sitemap
    python3 build/check_links.py --external   # also probe every external URL (slow, needs network)

Exit code 1 when anything is broken, so it can gate a publish or fail a CI job.
Findings are printed one per line as  <page>  <what>  <target>  <reason>
"""
import argparse
import concurrent.futures
import os
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'node_modules', 'tests', 'build', 'docs'}

ATTR = re.compile(r'''\b(href|src|action|poster|data-src)\s*=\s*(["'])(.*?)\2(\s*\+)?''', re.I)
CSSURL = re.compile(r'''url\(\s*["']?([^"')]+)["']?\s*\)''', re.I)
ID = re.compile(r'''\bid\s*=\s*(["'])([^"']+)\1''')
CANON = re.compile(r'''<link\b[^>]*rel=["']canonical["'][^>]*>''', re.I)
CANON_HREF = re.compile(r'''href=["']([^"']+)["']''', re.I)
TITLE = re.compile(r'<title[^>]*>(.*?)</title>', re.I | re.S)
NOINDEX = re.compile(r'''<meta\b[^>]*name=["']robots["'][^>]*content=["'][^"']*noindex''', re.I)
# Google Search Console verification files: not pages, no canonical or title, leave them exactly as they are.
VERIFICATION = re.compile(r'^google[0-9a-f]{8,}\.html$', re.I)


def pages():
    out = []
    for dp, dn, fns in os.walk(ROOT):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        for fn in sorted(fns):
            if fn.endswith('.html'):
                out.append(os.path.relpath(os.path.join(dp, fn), ROOT))
    return out


def resolve(page, target):
    """Return (repo-relative path or None, fragment) for an internal target."""
    if not target or target.startswith(('mailto:', 'tel:', 'javascript:', 'data:')):
        return None, None
    p = urlparse(target)
    if p.scheme in ('http', 'https'):
        if 'per-ankh-egypt.vercel.app' in p.netloc:
            path = p.path or '/'
        else:
            return None, None
    else:
        path = p.path
    frag = p.fragment or None
    if not path:
        return os.path.relpath(os.path.join(ROOT, page), ROOT), frag
    path = unquote(path)
    if path.startswith('/'):
        full = os.path.join(ROOT, path.lstrip('/'))
    else:
        full = os.path.normpath(os.path.join(ROOT, os.path.dirname(page), path))
    return full, frag


BASELINE = os.path.join(ROOT, 'build', 'link-baseline.txt')


def read_baseline():
    """Lines of 'kind<TAB>target<TAB>reason'. A target listed here is known broken and
    does not fail the check; it still appears in the output as a note. When a listed
    target stops failing, that is printed too, so the baseline cannot quietly rot."""
    known = {}
    if os.path.isfile(BASELINE):
        for line in open(BASELINE, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split('\t')
            if len(parts) >= 2:
                known[(parts[0].strip(), parts[1].strip())] = parts[2].strip() if len(parts) > 2 else ''
    return known


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--external', action='store_true', help='also probe external URLs (slow)')
    ap.add_argument('--external-limit', type=int, default=0, help='probe at most N external URLs, 0 = all')
    ap.add_argument('--notes', action='store_true', help='also list every bot-blocked or unverifiable external URL')
    args = ap.parse_args()

    all_pages = pages()
    page_set = set(all_pages)
    problems = []
    warnings = []
    checked_links = checked_assets = checked_anchors = 0
    ids_cache = {}

    def ids_of(path):
        if path not in ids_cache:
            try:
                h = open(path, encoding='utf-8', errors='replace').read()
            except OSError:
                h = ''
            ids_cache[path] = set(m.group(2) for m in ID.finditer(h))
        return ids_cache[path]

    for page in all_pages:
        html = open(os.path.join(ROOT, page), encoding='utf-8', errors='replace').read()
        # a value followed by + is a JavaScript prefix ('assets/beliefs/'+dn+'.webp'), not a link
        targets = [m.group(3).strip() for m in ATTR.finditer(html) if not m.group(4)]
        targets += [m.group(1).strip() for m in CSSURL.finditer(html)]
        for t in targets:
            if any(c in t for c in ('+', '${', '`', '\\')) or t.startswith(('intent:', 'encodeURIComponent')):
                continue  # a value built in JavaScript, not a link written in the page
            if not t or t.startswith(('data:', 'mailto:', 'tel:', 'javascript:', '#')):
                if t.startswith('#') and len(t) > 1:
                    checked_anchors += 1
                    if t[1:] not in ids_of(os.path.join(ROOT, page)):
                        problems.append((page, 'anchor', t, 'no element with that id on the page'))
                continue
            full, frag = resolve(page, t)
            if full is None:
                continue
            is_html_target = full.endswith('.html') or os.path.isdir(full)
            if is_html_target:
                checked_links += 1
                if os.path.isdir(full):
                    full = os.path.join(full, 'index.html')
                if not os.path.isfile(full):
                    problems.append((page, 'link', t, 'target page does not exist'))
                    continue
                if frag:
                    checked_anchors += 1
                    if frag not in ids_of(full):
                        problems.append((page, 'anchor', t, 'target page has no such id'))
            else:
                if re.search(r'\.(jpg|jpeg|png|webp|avif|gif|svg|mp3|css|js|woff2?|ico|xml|json)$', full, re.I):
                    checked_assets += 1
                    if not os.path.isfile(full):
                        problems.append((page, 'asset', t, 'file does not exist'))

        if NOINDEX.search(html) or VERIFICATION.match(os.path.basename(page)):
            continue
        if not CANON.search(html):
            problems.append((page, 'canonical', '-', 'no canonical link'))
        if not TITLE.search(html):
            problems.append((page, 'title', '-', 'no <title>'))

    external = {}
    if args.external:
        for page in all_pages:
            h = open(os.path.join(ROOT, page), encoding='utf-8', errors='replace').read()
            for m in ATTR.finditer(h):
                u = m.group(3).strip()
                if u.startswith(('http://', 'https://')) and 'per-ankh-egypt.vercel.app' not in u:
                    if re.search(r'\s', u):
                        problems.append((page, 'external-malformed', u[:80], 'href contains a space or prose after the URL'))
                        continue
                    external.setdefault(u, page)
        urls = sorted(external)
        if args.external_limit:
            urls = urls[:args.external_limit]

        def probe(u):
            req = urllib.request.Request(u, method='GET', headers={'User-Agent': 'per-ankh-link-check/1.0'})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return u, r.status
            except urllib.error.HTTPError as e:
                return u, e.code
            except Exception as e:
                return u, str(e)[:60]

        blocked = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for u, status in ex.map(probe, urls):
                if isinstance(status, int) and status < 400:
                    continue
                if isinstance(status, int) and status in (401, 403, 429):
                    # bot protection, not proof the page is gone: report, do not fail
                    blocked += 1
                    warnings.append((external[u], 'external-blocked', u, str(status)))
                    continue
                if isinstance(status, int) and status in (404, 410):
                    problems.append((external[u], 'external-dead', u, str(status)))
                    continue
                # anything else (5xx, TLS, DNS, timeout) is "could not verify from here",
                # which is not evidence that the page is gone
                warnings.append((external[u], 'external-unverified', u, str(status)))
        print(f'external urls probed {len(urls)}, {blocked} answered with a bot block (401/403/429) and are not counted as broken')

    # king cards on the homepage are built by JS from inline data; each needs its pair
    home = os.path.join(ROOT, 'index.html')
    if os.path.isfile(home):
        h = open(home, encoding='utf-8').read()
        for src in re.findall(r'"cardImage"\s*:\s*"([^"]+)"', h):
            for w in (720, 900):
                stem, _ = os.path.splitext(src.lstrip('/'))
                want = f'{stem}.{w}.webp'
                if not os.path.isfile(os.path.join(ROOT, want)):
                    problems.append(('index.html', 'card-image', want, 'card derivative is missing'))

    # sitemap
    sm_path = os.path.join(ROOT, 'sitemap.xml')
    sm_urls = []
    if os.path.isfile(sm_path):
        sm = open(sm_path, encoding='utf-8').read()
        sm_urls = re.findall(r'<loc>\s*([^<]+?)\s*</loc>', sm)
    sm_paths = set()
    for u in sm_urls:
        p = urlparse(u).path or '/'
        full = os.path.join(ROOT, p.lstrip('/'))
        if p.endswith('/') or p == '/':
            full = os.path.join(full, 'index.html')
        sm_paths.add(os.path.relpath(full, ROOT))
        if not os.path.isfile(full):
            problems.append(('sitemap.xml', 'sitemap', u, 'listed page does not exist'))

    def indexable(p):
        if VERIFICATION.match(os.path.basename(p)):
            return False
        h = open(os.path.join(ROOT, p), encoding='utf-8', errors='replace').read()
        return not NOINDEX.search(h)
    orphans = [p for p in all_pages if p not in sm_paths and indexable(p)]
    for p in orphans:
        problems.append((p, 'sitemap', '-', 'page exists but is not in sitemap.xml'))

    print(f'pages {len(all_pages)}  links {checked_links}  anchors {checked_anchors}  assets {checked_assets}  sitemap urls {len(sm_urls)}')
    for page, kind, target, why in problems:
        print(f'  {page}\t{kind}\t{target}\t{why}')
    known = read_baseline()
    remaining = []
    seen = set()
    kinds_checked = set(k for _, k, _, _ in problems) | set(k for _, k, _, _ in warnings)
    if args.external:
        kinds_checked |= {'external-dead', 'external-malformed'}
    for page, kind, target, why in problems:
        key = (kind, target)
        seen.add(key)
        if key in known:
            warnings.append((page, kind + '-known', target, known[key] or 'known broken'))
            continue
        remaining.append((page, kind, target, why))
    for kind, target in sorted(known):
        if kind not in kinds_checked:
            continue
        if (kind, target) not in seen:
            warnings.append(('-', kind + '-fixed?', target, 'listed in the baseline but no longer failing, remove the line if it is really fixed'))
    problems = remaining

    quiet = {}
    for page, kind, target, why in warnings:
        if kind in ('external-blocked', 'external-unverified') and not args.notes:
            quiet[kind] = quiet.get(kind, 0) + 1
            continue
        print(f'  note {page}\t{kind}\t{target}\t{why}')
    for kind, n in sorted(quiet.items()):
        print(f'  note {n} external url(s) {kind}, run with --notes to list them')
    print(f'{len(problems)} problem(s), {len(warnings)} note(s)')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
