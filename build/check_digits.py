#!/usr/bin/env python3
"""One numeral system: Latin 0123456789, everywhere the reader can see it.

The owner decided on 2026-12-26 that the site counts in Latin digits. Before that the tree
carried three systems at once: nine pages entirely Arabic-Indic, 125 entirely Latin, and
fourteen mixed inside the same page. A gate is the only thing that keeps a decision like this
from drifting back one render at a time, because the renderer, the data and a hand patch can
each put an Arabic-Indic digit back without anyone noticing.

  FAIL  an Arabic-Indic digit (U+0660-U+0669) in a page's text or in a data file
  OK    the same digit inside an id, a class or a URL, which is structure and not prose

Exit 0 when the tree is clean, 1 otherwise.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIGIT = re.compile('[\u0660-\u0669]')


def main():
    bad = []
    pages = [f for f in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)
             if 'node_modules' not in f]
    for f in pages:
        h = open(f, encoding='utf-8', errors='replace').read()
        text = re.sub(r'<[^>]*>', '', h)
        n = len(DIGIT.findall(text))
        if n:
            bad.append((os.path.relpath(f, ROOT), n, 'page text'))
    # A script writes text the reader sees too: the museum hall's measurement labels
    # were Arabic-Indic inside app_museum.js while every page and data file read 0.
    # A gate that reads the source and not what runs says zero while the reader sees ٢٣٠٫٣٥.
    for f in glob.glob(os.path.join(ROOT, '**', '*.js'), recursive=True):
        if 'node_modules' in f or '/vendor/' in f:
            continue
        h = open(f, encoding='utf-8', errors='replace').read()
        n = len(DIGIT.findall(h))
        if n:
            bad.append((os.path.relpath(f, ROOT), n, 'script'))
    for f in glob.glob(os.path.join(ROOT, 'data', '**', '*.json'), recursive=True):
        h = open(f, encoding='utf-8', errors='replace').read()
        n = len(DIGIT.findall(h))
        if n:
            bad.append((os.path.relpath(f, ROOT), n, 'data'))
    for rel, n, where in sorted(bad)[:40]:
        print('FAIL  %-52s %4d Arabic-Indic digit(s) in %s' % (rel, n, where))
    total = sum(n for _, n, _ in bad)
    print('digits guard: %d file(s) with Arabic-Indic digits · %d digit(s) · Latin only is the rule'
          % (len(bad), total))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
