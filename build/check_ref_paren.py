#!/usr/bin/env python3
"""Fail on a reference entry whose parenthesis opens and closes in different directions.

The defect this guards, found by eye on 20 Dec 2026 and fixed in c7b1ff27: a
reference item opened a parenthesis inside <bdi dir="ltr"> and closed it outside,
with an Arabic note in between.

    <bdi dir="ltr">... (London, 1905</bdi>; وصف الأقسام الاثني عشر) — <a>...</a>

On a right-to-left line the closing paren lands far from its opening and the
Arabic note interleaves into the Latin citation, so a reader looking for a source
cannot tell where the citation ends. 28 entries on 23 pages carried it.

A parenthesis is a direction-neutral character: it takes the direction of the run
it sits in. If the opening paren is inside a Latin run and the closing one is
outside it, the pair is split across two runs and will reorder. That is a text
defect, not a rendering opinion, so this gate is blocking.

  python3 build/check_ref_paren.py              # the tree
  python3 build/check_ref_paren.py --selftest   # prove it fails on purpose
  python3 build/check_ref_paren.py --root DIR

Exit 0 = every reference entry has balanced parentheses inside each <bdi dir="ltr">.
Exit 1 = at least one entry splits a pair across runs.
"""
import argparse
import glob
import os
import re
import sys

LI = re.compile(r'<li id="(r[^"]+)">(.*?)</li>', re.S)
BDI = re.compile(r'<bdi dir="ltr">(.*?)</bdi>', re.S)
TAG = re.compile(r'<[^>]+>')


def text_of(fragment):
    return TAG.sub('', fragment)


def unbalanced(fragment):
    t = text_of(fragment)
    return t.count('(') != t.count(')')


def scan(root):
    """Return [(page, li_id, bdi_text)] for every entry that splits a paren pair."""
    out = []
    for path in sorted(glob.glob(os.path.join(root, '**', 'index.html'), recursive=True)):
        try:
            html = open(path, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        if '<li id="r' not in html:
            continue
        for item in LI.finditer(html):
            for run in BDI.finditer(item.group(2)):
                if unbalanced(run.group(1)):
                    out.append((os.path.relpath(path, root), item.group(1),
                                text_of(run.group(1)).strip()[:70]))
    return out


def selftest():
    """Prove the detector fires on the shape it exists for, and stays quiet otherwise."""
    bad = ('<li id="r4"><bdi dir="ltr">E.A. Wallis Budge, The Gods of the Egyptians, '
           'vol. 1 (London, 1904, pp. <span dir="ltr">20-21</span></bdi>، والفصل '
           'الثالث عشر «تحوت وماعت») — <a href="#">x</a></li>')
    good = ('<li id="r4"><bdi dir="ltr">E.A. Wallis Budge, The Gods of the Egyptians, '
            'vol. 1 (London, 1904, pp. <span dir="ltr">20-21</span>)</bdi> '
            '<bdi dir="ltr">— <a href="#">x</a></bdi> '
            '<bdi dir="rtl">، والفصل الثالث عشر «تحوت وماعت»</bdi></li>')
    cases = [('split pair', bad, True), ('closed inside', good, False),
             ('no parens at all', '<li id="r1"><bdi dir="ltr">Britannica</bdi></li>', False),
             ('balanced pair inside', '<li id="r2"><bdi dir="ltr">(London, 1904)</bdi></li>', False)]
    ok = True
    for name, html, should_flag in cases:
        flagged = False
        for item in LI.finditer(html):
            for run in BDI.finditer(item.group(2)):
                if unbalanced(run.group(1)):
                    flagged = True
        status = 'PASS' if flagged == should_flag else 'FAIL'
        if flagged != should_flag:
            ok = False
        print('  %-22s expected %-5s got %-5s  %s'
              % (name, should_flag, flagged, status))
    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def main(argv):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('--root', default=None)
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv[1:])
    if args.selftest:
        return selftest()
    root = args.root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bad = scan(root)
    for page, li, snippet in bad:
        print('FAIL %-42s %-5s %s' % (page, li, snippet))
    pages = len({p for p, _, _ in bad})
    print('ref_paren guard: %d reference entr%s on %d page(s) split a parenthesis '
          'across direction runs' % (len(bad), 'y' if len(bad) == 1 else 'ies', pages))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
