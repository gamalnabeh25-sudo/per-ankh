#!/usr/bin/env python3
"""fix_inline_spacing.py - put one space between a status chip and the text before it.

The rule, applied once over the tree:

    </b><span class="vr">      ->  </b> <span class="vr">
    </span><span class="bdg d"> ->  </span> <span class="bdg d">

Only a status chip (<span class="bdg ...">, <span class="vr ...">) is touched, and only
when a closing inline tag sits right before it with no whitespace. Nothing else in the
file changes: the script counts every byte it adds and refuses if the only difference
between the old and new file is not whitespace.

  python3 build/fix_inline_spacing.py --check   # how many places, change nothing
  python3 build/fix_inline_spacing.py           # fix them, print what changed
"""
import argparse, glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

STATUS = re.compile(r'<span class="(bdg|vr)\b[^"]*">')
GLUED = re.compile(r'(</(?:b|i|em|strong|span|a|sup|sub|small|mark|abbr|code)>)$')


def pages():
    for p in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith(('node_modules', '.git', 'build')):
            continue
        yield rel, p


def fix_text(t):
    out = []
    pos = 0
    n = 0
    for m in STATUS.finditer(t):
        head = t[pos:m.start()]
        g = GLUED.search(head)
        if not g:
            continue
        out.append(head[:g.start()] + g.group(1) + ' ')
        pos = m.start()
        n += 1
    out.append(t[pos:])
    return ''.join(out), n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args(argv)

    total = 0
    touched = 0
    for rel, path in pages():
        t = open(path, encoding='utf-8', errors='replace').read()
        new, n = fix_text(t)
        if not n:
            continue
        # the only difference must be the spaces this rule adds
        if new.replace(' ', '') != t.replace(' ', '') or new.count(' ') != t.count(' ') + n:
            print('REFUSE %s: the edit is not whitespace-only' % rel)
            return 2
        total += n
        touched += 1
        print('%-46s %d space(s)' % (rel, n))
        if not args.check:
            open(path, 'w', encoding='utf-8').write(new)
    print('places: %d on %d page(s)%s' % (total, touched, ' (nothing written, --check)' if args.check else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
