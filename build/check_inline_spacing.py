#!/usr/bin/env python3
"""check_inline_spacing.py - no status chip touches the text before it.

The badge and the role chip sit in the same views header as the author's name:

    <div class="vh"><b>بادج (1904)</b><span class="bdg d">محل خلاف</span></div>

On screen the chips are separate pills, 14px apart by CSS. In the text they are not:
whoever copies the sentence gets «بادج (1904)محل خلاف» as one word, and a screen
reader reads it as one word. The site is read by researchers and copying is how they
use it, so the text has to carry the separation too.

What counts as a defect: a status span - <span class="bdg ..."> (the badge) or
<span class="vr ..."> (the role chip) - whose immediately preceding characters are a
closing inline tag with no whitespace between them. A block boundary is not a defect:
<p class="pt"><span class="bdg v">موثّق</span> already reads as its own word because
the paragraph break is whitespace. What glues is </b><span ...> and </span><span ...>.

Anything that has this shape and is not a defect goes in known_inline_spacing.txt by
name, with a written reason. Nothing is filtered silently: every shape found is
printed with its count, including the ones the known list covers.

  python3 build/check_inline_spacing.py            # report, exit 1 if any defect
  python3 build/check_inline_spacing.py --list     # every defect with its context
  python3 build/check_inline_spacing.py --selftest # prove both directions fire
"""
import argparse, glob, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KNOWN = os.path.join(HERE, 'known_inline_spacing.txt')

STATUS = re.compile(r'<span class="(bdg|vr)\b[^"]*">')
GLUED = re.compile(r'</(b|i|em|strong|span|a|sup|sub|small|mark|abbr|code)>$')


def pages():
    for p in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith(('node_modules', '.git', 'build')):
            continue
        yield rel, p


def scan():
    out = []
    for rel, path in pages():
        t = open(path, encoding='utf-8', errors='replace').read()
        for m in STATUS.finditer(t):
            head = t[:m.start()]
            g = GLUED.search(head)
            if not g:
                continue
            shape = '</%s><span class="%s"' % (g.group(1), m.group(1))
            out.append((rel, shape, head[-60:], t[m.start():m.start() + 90]))
    return out


def load_known():
    known = set()
    if not os.path.exists(KNOWN):
        return known
    for line in open(KNOWN, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        cols = line.split('\t')
        if len(cols) >= 2:
            known.add((cols[0], cols[1]))
    return known


def fires(html):
    return any(GLUED.search(html[:m.start()]) for m in STATUS.finditer(html))


def selftest():
    cases = [
        ('glued views header fires', fires('<div class="vh"><b>بادج (1904)</b><span class="bdg d">محل خلاف</span></div>'), True),
        ('spaced views header is silent', fires('<div class="vh"><b>بادج (1904)</b> <span class="bdg d">محل خلاف</span></div>'), False),
        ('block boundary is silent', fires('<p class="pt"><span class="bdg v">موثّق</span> نص</p>'), False),
        ('role chip after a name fires', fires('<div class="vh"><b>سليم حسن</b><span class="vr">عالم آثار مصري</span></div>'), True),
    ]
    bad = 0
    for label, got, want in cases:
        ok = got == want
        bad += 0 if ok else 1
        print(('PASS ' if ok else 'FAIL ') + label)
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)

    if args.selftest:
        rc = selftest()
        print('selftest:', 'PASS' if rc == 0 else 'FAIL')
        return rc

    found = scan()
    shapes = Counter(s for _, s, _, _ in found)
    known = load_known()

    print('pages scanned: %d' % len(list(pages())))
    print('every shape found, with its count:')
    for shape, n in shapes.most_common():
        print('  %4d  %s' % (n, shape))

    unowned = [f for f in found if (f[0], f[1]) not in known]
    if args.list or unowned:
        for rel, shape, before, after in unowned[:80]:
            print('  GLUED %-44s %s' % (rel, shape))
            print('        before: ...%s' % before.replace('\n', ' '))
            print('        after : %s' % after.replace('\n', ' ')[:90])
    print('glued: %d place(s) on %d page(s) · known by name: %d · defects: %d'
          % (len(found), len({r for r, _, _, _ in found}), len(found) - len(unowned), len(unowned)))
    return 0 if not unowned else 1


if __name__ == '__main__':
    sys.exit(main())
