#!/usr/bin/env python3
"""Prove the number-range wrap changes nothing but the wrap.

The wrap puts `<span dir="ltr">` around a digit range so «ص256-257» reads left to
right. This runs it over every page in memory, takes the result apart again, and
requires the page to come back byte for byte. A page that comes back different is
a page where the script changed something a reader can see: a tag name written as
text, a word moved, a space lost.

It does not look at git and it does not need a baseline: it tests the tool, not
the tree, so it keeps working after any number of content commits.

Proven both ways. The version of wrap_number_ranges.py that shipped on main writes
the tag name as text before some style tags (119 pages ended up with «style<style»)
and fails here on those pages; the fixed one passes on every page.

The tool's own cases run first (wrap_number_ranges.py --selftest): a Latin range and
an Arabic-Indic one, and the year/month date that must not be touched. A tool that
stops wrapping the Latin range still comes back byte for byte here, so identity
alone cannot tell a working wrap from a switched-off one.

  python3 build/check_wrap_identity.py [path/to/wrap_number_ranges.py]
"""
import glob
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(ROOT, 'build', 'wrap_number_ranges.py')
# A wrap this script could have written: a digit or Arabic-Indic digit first, no
# tags inside. Stripping anything else would hide a change instead of testing it.
# Two forms are correct: the plain one older pages carry, and the styled one that
# keeps Arabic-Indic digits in order. Nothing else is accepted, because widening
# this would let a wrong wrap through instead of failing it.
WRAP = re.compile(r'<span dir="ltr"(?: style="unicode-bidi:isolate-override")?>'
                  r'([\d\u0660-\u0669][^<]*)</span>')


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def load(path):
    spec = importlib.util.spec_from_file_location('wrap_number_ranges', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv):
    path = argv[0] if argv else DEFAULT
    mod = load(path)
    # The tool's own cases first: identity proves the wrap is harmless, not that it
    # still wraps anything. A script switched off for every range passes identity.
    if hasattr(mod, 'selftest') and mod.selftest() != 0:
        return 1
    checked = changed = 0
    bad = []
    for p in pages():
        src = open(p, encoding='utf-8', errors='replace').read()
        # Unwrap first, so the test always runs the transform: a tree that is
        # already wrapped would otherwise pass without the script doing anything.
        src = WRAP.sub(r'\1', src)
        out, n = mod.wrap(src)
        checked += 1
        if not n:
            continue
        changed += n
        if WRAP.sub(r'\1', out) != src:
            bad.append(os.path.relpath(p, ROOT))
    for f in bad[:10]:
        print('FAIL %s' % f)
    print('wrap identity: %d page(s) checked, %d wrap(s) applied in memory, '
          '%d page(s) came back different, %d problem(s)'
          % (checked, changed, len(bad), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
