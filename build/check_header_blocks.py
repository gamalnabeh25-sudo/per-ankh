#!/usr/bin/env python3
"""A page carrying the shared header carries the stylesheets that style it.

44 pages had the #pash header without pa-shell, pa-menu-bg and pa-menu-cards,
so the menu button drew as a grey system button on every phone. The header is
only the markup; the four blocks are what make it the same header everywhere.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEED = ('pa-shell', 'pa-menu-bg', 'pa-menu-cards', 'pa-brand360')


def main():
    bad = []
    pages = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        raw = open(p, encoding='utf-8', errors='replace').read()
        if 'id="pash"' not in raw:
            continue
        pages += 1
        lack = [k for k in NEED if 'id="%s"' % k not in raw]
        if lack:
            bad.append((os.path.relpath(p, ROOT), lack))
    print('pages with the shared header: %d | missing a stylesheet block: %d' % (pages, len(bad)))
    for rel, lack in bad[:20]:
        print('  MISSING %s: %s' % (rel, ', '.join(lack)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
