#!/usr/bin/env python3
"""No duplicate line in a king's source_notes.

source_notes is the file's own log of what was added to the page and why. A line
that appears twice is not history, it is a copy: the same fact logged again adds
nothing and hides which of the two is the real entry. 933 such lines had piled up
in 107 files before this gate existed, because every rewrite appended instead of
checking.

  python3 build/check_source_notes.py            # every king data file
  python3 build/check_source_notes.py --list     # print the duplicate lines

Exit 0 = no duplicate. Exit 1 = a duplicate line found.
"""
import glob, json, os, sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def files():
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'kings', '*.json'))):
        if f.endswith('.images.json'):
            continue
        yield f


def main():
    show = '--list' in sys.argv
    bad = 0
    checked = 0
    lines = 0
    for f in files():
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception as e:
            print('UNREADABLE %-46s %s' % (os.path.relpath(f, ROOT), e))
            bad += 1
            continue
        if not isinstance(d, dict):
            continue
        sn = d.get('source_notes') or []
        if not sn:
            continue
        checked += 1
        lines += len(sn)
        c = Counter(sn)
        dups = {k: v for k, v in c.items() if v > 1}
        if dups:
            bad += 1
            print('DUPLICATE %-46s %d line(s)' % (os.path.relpath(f, ROOT), sum(v - 1 for v in dups.values())))
            if show:
                for k, v in dups.items():
                    print('    x%d  %s' % (v, k[:110]))
    print('source_notes: %d files · %d lines · %d file(s) with a duplicate line'
          % (checked, lines, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
