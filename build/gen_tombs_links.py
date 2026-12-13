#!/usr/bin/env python3
"""A site page links its own tombs index, and the count comes from the tombs.

The index was built and nothing on the site page pointed at it, so the tombs
were reachable only from the sitemap. The number in the link is counted from
the tomb directories, never typed, and the block is rewritten in place on every
run so it cannot drift.

Usage:  python3 build/gen_tombs_links.py [--write]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = '<!-- pa-tombs-link -->'
END = '<!-- /pa-tombs-link -->'


def site_name(page):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''


def main():
    write = '--write' in sys.argv
    rows = []
    for page in sorted(glob.glob(os.path.join(ROOT, 'sites', '*', 'index.html'))):
        d = os.path.dirname(page)
        tombs = sorted(t for t in glob.glob(os.path.join(d, 'tombs', '*', 'index.html')))
        if not tombs:
            continue
        rel = '/' + os.path.relpath(d, ROOT).replace(os.sep, '/') + '/'
        raw = open(page, encoding='utf-8').read()
        name = site_name(raw)
        block = ('%s<nav class="pa-tombs-link" aria-label="فهرس المقابر">'
                 '<a href="%stombs/"><b>مقابر %s (%d)</b>'
                 '<span>فهرس كل مقبرة بصفحتها</span></a></nav>%s'
                 % (START, rel, html.escape(name), len(tombs), END))
        if START in raw:
            raw = re.sub(re.escape(START) + '.*?' + re.escape(END), block, raw, flags=re.S)
        else:
            i = raw.find('</h1>')
            i = raw.find('>', i) + 1 if i >= 0 else raw.find('<main')
            raw = raw[:i] + block + raw[i:]
        rows.append((rel, name, len(tombs)))
        if write:
            open(page, 'w', encoding='utf-8').write(raw)
    print('sites with tombs: %d | tombs linked: %d | tombs counted: %d'
          % (len(rows), len(rows), sum(r[2] for r in rows)))
    for rel, name, n in rows:
        print('  %-26s %-14s %d tombs' % (rel, name, n))
    if write:
        print('written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
