#!/usr/bin/env python3
"""Every dispute block on references/ points at a page that exists, and is named.

The blocks were written one per HTML file on disk, so a redirect stub with no
data row got a block whose summary was the file path - kings/142-amnmsw/index.html
- and whose content belonged to another king. Three things must hold:

  * the summary is a name, never a file path;
  * a block that opens a king page opens a king the data has;
  * a block that opens any other page opens a file that exists.

A block for a page not built yet is allowed when it says so («قريبًا»).
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'references', 'index.html')
BLOCK = re.compile(r'<details class="dg".*?</details>', re.S)
SUMMARY = re.compile(r'<summary[^>]*>(.*?)</summary>', re.S)
LINK = re.compile(r'<a href="(/[^"]*)"')
SOON = re.compile(r'class="soon"')


def exists(path):
    p = path.split('#')[0].split('?')[0]
    if not p.startswith('/'):
        return True
    f = os.path.join(ROOT, p.lstrip('/'))
    return os.path.isfile(f) or os.path.isfile(os.path.join(f, 'index.html'))


def main():
    known = set()
    for f in glob.glob(os.path.join(ROOT, 'data', 'kings', '*.json')):
        base = os.path.basename(f)
        if base == 'index.json' or '.images.' in base:
            continue
        known.add(base[:-5])

    raw = open(PAGE, encoding='utf-8').read()
    blocks = BLOCK.findall(raw)
    path_titled, bad_king, broken, nolink, soon, ok = [], [], [], [], 0, 0
    for b in blocks:
        title = re.sub(r'<[^>]*>', '', SUMMARY.search(b).group(1)).strip() if SUMMARY.search(b) else ''
        link = LINK.search(b)
        href = link.group(1) if link else ''
        if title.endswith('.html') or '/' in title:
            path_titled.append((title, href))
            continue
        if not href:
            if SOON.search(b):
                soon += 1
            else:
                nolink.append((title, ''))
            continue
        m = re.match(r'^/kings/([^/]+)/?$', href)
        if m:
            if m.group(1) in known:
                ok += 1
            else:
                bad_king.append((title, href))
        elif exists(href):
            ok += 1
        else:
            broken.append((title, href))
    print('dispute blocks: %d | page exists: %d | not built yet, marked soon: %d | no link at all: %d '
          '| titled with a file path: %d | king link the data does not have: %d | link that goes nowhere: %d'
          % (len(blocks), ok, soon, len(nolink), len(path_titled), len(bad_king), len(broken)))
    for t, _ in nolink[:6]:
        print('  NOLINK «%s»' % t)
    for label, rows in (('PATH', path_titled), ('KING', bad_king), ('DEAD', broken)):
        for t, h in rows[:10]:
            print('  %-4s «%s» -> %s' % (label, t, h))
    return 1 if (path_titled or bad_king or broken) else 0


if __name__ == '__main__':
    sys.exit(main())
