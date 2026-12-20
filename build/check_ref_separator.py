#!/usr/bin/env python3
"""Watch the separator between a reference citation and its link.

The defect this watches, found by eye on 20 Dec 2026: the separator «—» sat
outside both direction runs, in the right-to-left paragraph, so when a Latin
citation wrapped, the separator was drawn at the START of the wrapped remainder:

    E.A. Wallis Budge, The Gods of the Egyptians, vol. 1 (London, 1904, pp.
    — 20-21)

The reader sees a dash in front of the page range, not in front of the link.
The repair binds the separator to the link in one run that starts its own line:

    <bdi dir="ltr" style="display:block">—\u00a0<a href="...">...</a></bdi>

Scope, widened on 20 Dec 2026: the defect is not only in the numbered reference
items. On 33e98f18 the tree carried 611 dash-links: 305 inside <li id="r...">
and 306 outside them (271 in references/index.html, 17 on the home page, 9 on
kings/001-narmr, 9 in <p class="refs"> on the era pages). The first version of
this gate counted the 305 and read 0 while 306 broken links were still shipping.
It now counts every <li> and every <p class="refs">.

This gate is a WARNING until the shape has held still. It reports every
reference item whose link is not preceded by a separator inside the same run,
and exits 0 unless --blocking is given. Once it reads 0 on a clean tree a few
times in a row, wire it with --blocking.

  python3 build/check_ref_separator.py               # warn (exit 0)
  python3 build/check_ref_separator.py --blocking    # fail (exit 1)
  python3 build/check_ref_separator.py --selftest    # prove it fires on purpose
"""
import argparse
import glob
import os
import re
import sys

ITEM = re.compile(r'<li\b([^>]*)>(.*?)</li>|<p class="refs">(.*?)</p>', re.S)
ID = re.compile(r'id="([^"]+)"')
# a link that is preceded by a dash which is NOT inside the same element
LOOSE = re.compile(r'—\s*<a ')
# the repaired shape: the dash and the link inside one bdi
BOUND = re.compile(r'<bdi dir="ltr"[^>]*>—\s*<a ')


def items(html):
    """Every place a citation can carry a dash-link: any <li>, and <p class="refs">."""
    n = 0
    for m in ITEM.finditer(html):
        n += 1
        if m.group(1) is not None:
            mid = ID.search(m.group(1))
            yield (mid.group(1) if mid else 'item#%d' % n), m.group(2)
        else:
            yield 'p.refs#%d' % n, m.group(3)


def scan(root):
    out = []
    for path in sorted(glob.glob(os.path.join(root, '**', 'index.html'), recursive=True)):
        try:
            html = open(path, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        if '—' not in html:
            continue
        for label, body in items(html):
            loose = len(LOOSE.findall(body))
            bound = len(BOUND.findall(body))
            if loose > bound:
                out.append((os.path.relpath(path, root), label, loose - bound))
    return out


def selftest():
    cases = [
        ('dash outside the run',
         '<li id="r4"><bdi dir="ltr">Budge (London, 1905</bdi>; note) — <a href="#">x</a></li>', True),
        ('dash bound to the link',
         '<li id="r4"><bdi dir="ltr">Budge (London, 1905)</bdi> <bdi dir="ltr" style="display:block">— <a href="#">x</a></bdi></li>', False),
        ('dash loose in an un-numbered li',
         '<ol class="rl"><li>Fakhry, The Pyramids (1961) — <a href="#">x</a></li></ol>', True),
        ('dash loose in p.refs',
         '<p class="refs">Saleh, The Near East — <a href="#">x</a></p>', True),
        ('dash bound in an un-numbered li',
         '<ol class="rl"><li>Fakhry <bdi dir="ltr" style="display:block">— <a href="#">x</a></bdi></li></ol>', False),
        ('no separator at all',
         '<li id="r1"><bdi dir="ltr">Britannica</bdi> <a href="#">x</a></li>', False),
    ]
    ok = True
    for name, html, should_flag in cases:
        flagged = False
        for _label, body in items(html):
            if len(LOOSE.findall(body)) > len(BOUND.findall(body)):
                flagged = True
        status = 'PASS' if flagged == should_flag else 'FAIL'
        if flagged != should_flag:
            ok = False
        print('  %-24s expected %-5s got %-5s  %s' % (name, should_flag, flagged, status))
    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def main(argv):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('--root', default=None)
    ap.add_argument('--blocking', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv[1:])
    if args.selftest:
        return selftest()
    root = args.root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bad = scan(root)
    for page, li, n in bad[:40]:
        print('WARN %-42s %-5s %d link(s) with a loose separator' % (page, li, n))
    if len(bad) > 40:
        print('WARN ... and %d more' % (len(bad) - 40))
    pages = len({p for p, _, _ in bad})
    print('ref_separator guard: %d item(s) on %d page(s) carry the separator '
          'outside the run that holds the link%s'
          % (len(bad), pages, '' if args.blocking else ' (warning only)'))
    if args.blocking and bad:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
