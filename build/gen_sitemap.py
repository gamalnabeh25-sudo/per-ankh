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
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://per-ankh-egypt.vercel.app'
SITEMAP = os.path.join(ROOT, 'sitemap.xml')

# Pages that exist as files but are not content the map should offer.
EXCLUDE = {
    '/kings/142-amnmsw': 'redirect page (meta refresh to /kings/074-amnmsh/), not content',
    '/3d/3d/djoser-interior': 'duplicate nested copy of /3d/djoser-interior/; no page links to it',
    # Orphans: the page exists but no page links to it, so the map would advertise
    # something a visitor cannot reach by clicking. check_reachability.py fails on
    # exactly this, so the two checks agree: a page joins the map when it is linked,
    # and linking it is a content decision, not a sitemap one.
    '/kings/019-khwfw/interior': 'orphan: no inbound link; link it from /kings/019-khwfw/ first',
    '/museum/hall': 'orphan: linked only by a script at runtime; link it from a page first',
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
    if a.write:
        write(pages)
        return 0
    return check(pages)


if __name__ == '__main__':
    sys.exit(main())
