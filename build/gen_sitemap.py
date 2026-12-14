#!/usr/bin/env python3
"""Build sitemap.xml from the tree, and check that the committed file matches it.

A sitemap that is hand-carried in a batch is a snapshot, and a snapshot goes stale:
the tombs batch arrived with a 289-URL map that had gained two new tomb pages and
lost /gallery/, /beliefs/ and /museum/ - three live sections dropped out of the map
without anything on the site changing. The file is generated here instead, from the
tree it describes.

    python3 build/gen_sitemap.py --write     # rewrite sitemap.xml from the tree
    python3 build/gen_sitemap.py --check     # exit 1 when the file and the tree disagree

Every directory that holds an index.html is a page, except the entries in EXCLUDE,
and each of those says why it is not content. --check prints both directions: pages
with no line in the map, and lines with no page behind them.
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://per-ankh-egypt.vercel.app'
SITEMAP = os.path.join(ROOT, 'sitemap.xml')

# Pages that exist as files but are not content the map should offer.
EXCLUDE = {
    '/kings/142-amnmsw': 'redirect page (meta refresh to /kings/074-amnmsh/), not content',
    '/3d/3d/djoser-interior': 'duplicate nested copy of /3d/djoser-interior/; no page links to it',
    # Two pages sat here as orphans with a written reason. Both reasons were false:
    # /kings/019-khwfw/interior is linked by <a href="interior/"> on its parent page,
    # and /museum/hall carries six real <a href="/museum/hall/"> links on five pages.
    # A reason typed by hand stops being true when the tree changes under it, and
    # nothing was re-reading it. stale_exclusions() below now re-reads every entry
    # that claims a page is unreachable, and fails when the claim is no longer true.
}


def pages_in_tree():
    found = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in ('.git', 'node_modules', '_shots')]
        if 'index.html' not in filenames:
            continue
        rel = os.path.relpath(dirpath, ROOT)
        path = '/' if rel == '.' else '/' + rel.replace(os.sep, '/')
        if path in EXCLUDE:
            continue
        found.add(path)
    return found


def inbound_links():
    """target page -> set of pages carrying a real <a href> to it.

    <script> is stripped first: a URL built at runtime is not a link a visitor can
    click in the markup, and that difference is exactly what was misread before.
    """
    found = {}
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in ('.git', 'node_modules', '_shots')]
        if 'index.html' not in filenames:
            continue
        rel = os.path.relpath(dirpath, ROOT)
        here = '/' if rel == '.' else '/' + rel.replace(os.sep, '/')
        html = open(os.path.join(dirpath, 'index.html'), encoding='utf-8', errors='replace').read()
        html = re.sub(r'<script\b.*?</script>', ' ', html, flags=re.S | re.I)
        for href in re.findall(r'<a\b[^>]*?href="([^"]+)"', html, re.I):
            if href.startswith(('http:', 'https:', 'mailto:', 'tel:', '#', 'javascript:')):
                continue
            target = href.split('#')[0].split('?')[0]
            if not target:
                continue
            if target.startswith('/'):
                path = target
            else:
                path = (here.rstrip('/') + '/' + target) if here != '/' else '/' + target
            parts = []
            for seg in path.split('/'):
                if seg in ('', '.'):
                    continue
                if seg == '..':
                    if parts:
                        parts.pop()
                    continue
                parts.append(seg)
            path = '/' + '/'.join(parts)
            if path != '/' and not path.endswith('/'):
                path += '/'
            found.setdefault(path, set()).add(here)
    return found


def stale_exclusions():
    """EXCLUDE entries that claim a page is unreachable while a real link exists."""
    bad = []
    inbound = None
    for path, why in sorted(EXCLUDE.items()):
        # Every exclusion except a redirect claims the page is not offered to a
        # visitor by clicking. That claim is re-read here, whatever words it uses.
        if 'redirect' in why.lower():
            continue
        if inbound is None:
            inbound = inbound_links()
        key = path if path.endswith('/') else path + '/'
        sources = sorted(inbound.get(key, ()))
        if sources:
            bad.append((path, why, sources))
    return bad


def report_stale(bad):
    for path, why, sources in bad:
        print('STALE EXCLUSION  %s' % path)
        print('  the reason says: %s' % why)
        print('  but %d page(s) link it: %s' % (len(sources), ', '.join(sources)))
    return 1 if bad else 0


def urls_of(pages):
    out = []
    for p in sorted(pages, key=lambda x: (x != '/', x)):
        out.append('%s/' % BASE if p == '/' else '%s%s/' % (BASE, p))
    return out


def read_sitemap():
    if not os.path.exists(SITEMAP):
        return []
    body = open(SITEMAP, encoding='utf-8').read()
    urls = []
    for line in body.splitlines():
        line = line.strip()
        if line.startswith('<url>') and '<loc>' in line:
            start = line.index('<loc>') + len('<loc>')
            end = line.index('</loc>')
            urls.append(line[start:end])
    return urls


def write(pages):
    urls = urls_of(pages)
    body = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    body += ['  <url><loc>%s</loc></url>' % u for u in urls]
    body.append('</urlset>')
    open(SITEMAP, 'w', encoding='utf-8').write('\n'.join(body) + '\n')
    print('sitemap.xml written: %d URLs from %d pages in the tree' % (len(urls), len(pages)))
    for path, why in sorted(EXCLUDE.items()):
        print('  excluded %-28s %s' % (path, why))


def check(pages):
    want = set(urls_of(pages))
    have = set(read_sitemap())
    missing = sorted(want - have)
    extra = sorted(have - want)
    print('sitemap: %d URLs in the file, %d pages in the tree' % (len(have), len(pages)))
    for u in missing:
        print('  PAGE NOT IN SITEMAP  %s' % u)
    for u in extra:
        print('  SITEMAP LINE HAS NO PAGE  %s' % u)
    if missing or extra:
        print('sitemap: FAIL')
        return 1
    print('sitemap: pass - every page is in the map and every line has a page')
    return 0


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true')
    g.add_argument('--check', action='store_true')
    a = ap.parse_args()
    pages = pages_in_tree()
    stale = report_stale(stale_exclusions())
    if stale:
        print('sitemap: FAIL - an exclusion says a page is unreachable and it is linked')
        return stale
    if a.write:
        write(pages)
        return 0
    return check(pages)


if __name__ == '__main__':
    sys.exit(main())
