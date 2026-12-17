#!/usr/bin/env python3
"""Freeze how many pictures each page draws, and which ones, before anyone rebuilds a page.

The pages carry 1062 pictures across 140 king pages and the data carries none of them, so a
rebuild from the data deletes every responsive image. That is a real problem with a real fix
later; this file is the guard until then, and it is not the fix.

  python3 build/page_picture_snapshot.py --write     # write data/page-picture-snapshot.json
  python3 build/page_picture_snapshot.py             # check: any page that differs fails
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data/page-picture-snapshot.json')
PIC = re.compile(r'<picture\b.*?</picture>', re.S)
SRC = re.compile(r'(?:src|srcset)="([^"]+)"')


def pages():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        if '/.git' in dirpath:
            continue
        if 'index.html' in filenames:
            yield os.path.join(dirpath, 'index.html')


def snapshot():
    out = {}
    for path in sorted(pages()):
        html = open(path, encoding='utf-8', errors='replace').read()
        pics = PIC.findall(html)
        names = sorted(set(m for p in pics for m in SRC.findall(p)))
        out[os.path.relpath(path, ROOT)] = {
            'pictures': len(pics),
            'names_sha256': hashlib.sha256('\n'.join(names).encode('utf-8')).hexdigest()[:16],
        }
    return out


def main(argv):
    now = snapshot()
    if '--write' in argv:
        json.dump(now, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
        print('wrote %s: %d page(s), %d picture(s)' % (os.path.relpath(OUT, ROOT), len(now),
                                                       sum(v['pictures'] for v in now.values())))
        return 0
    old = json.load(open(OUT, encoding='utf-8'))
    bad = []
    for page, val in sorted(old.items()):
        cur = now.get(page)
        if cur is None:
            bad.append('%s: page is gone' % page)
        elif cur['pictures'] != val['pictures']:
            bad.append('%s: %d pictures now, %d in the snapshot' % (page, cur['pictures'], val['pictures']))
        elif cur['names_sha256'] != val['names_sha256']:
            bad.append('%s: same count, different images' % page)
    for page in sorted(set(now) - set(old)):
        if now[page]['pictures']:
            bad.append('%s: %d picture(s) on a page the snapshot does not have' % (page, now[page]['pictures']))
    print('picture snapshot: %d page(s) frozen | %d picture(s) | %d difference(s)'
          % (len(old), sum(v['pictures'] for v in old.values()), len(bad)))
    for b in bad[:20]:
        print('  FAIL ' + b)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
