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


def load_baseline(argv):
    """Pages the gate knows about by name, so it fails on anything new."""
    if '--baseline' not in argv:
        return set()
    p = argv[argv.index('--baseline') + 1]
    if not os.path.isabs(p):
        p = os.path.join(ROOT, p)
    known = set()
    for line in open(p, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#'):
            known.add(line)
    return known


def main():
    argv = sys.argv[1:]
    known = load_baseline(argv)
    bad, skipped = [], 0
    pages = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        raw = open(p, encoding='utf-8', errors='replace').read()
        if 'id="pash"' not in raw:
            continue
        pages += 1
        lack = [k for k in NEED if 'id="%s"' % k not in raw]
        if lack:
            rel = os.path.relpath(p, ROOT)
            if rel in known:
                skipped += 1
                continue
            bad.append((rel, lack))
    print('pages with the shared header: %d | known without the blocks: %d | new: %d'
          % (pages, skipped, len(bad)))
    for rel, lack in bad[:20]:
        print('  MISSING %s: %s' % (rel, ', '.join(lack)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
