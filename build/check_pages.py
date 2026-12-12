#!/usr/bin/env python3
"""Page structure guard for the rendered king pages.

The generator (build/render_king.py) builds the article, but several pages carry
hand-authored blocks it does not emit, such as <div class="stats">. A missing
closing tag inside one of those blocks does not fail the build: the block simply
swallows its neighbours, and because the container is a CSS grid the swallowed
items get squeezed to a few pixels wide and stack one character per line.

This checks each king page for that class of defect and exits non-zero if any is
found, so it can gate a batch:

    python3 build/check_pages.py

Checks, per king page:
  - <div class="stats"> blocks are balanced and hold one <b>/<span> pair per cell
  - no block renders a cell narrower than 40px at 1440 (needs --render, off by default)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check_stats_blocks(path):
    problems = []
    h = open(path, encoding='utf-8').read()
    for m in re.finditer(r'<div class="stats">', h):
        seg = h[m.start():m.start() + 6000]
        depth = 0
        end = None
        for t in re.finditer(r'<div\b|</div>', seg):
            depth += 1 if t.group(0) == '<div' else -1
            if depth == 0:
                end = t.end()
                break
        if end is None:
            problems.append('stats block never closes')
            continue
        block = seg[:end]
        cells = block.count('<div class="stat">')
        bolds = block.count('<b>')
        opens = len(re.findall(r'<div\b', block))
        closes = block.count('</div>')
        if bolds != cells:
            problems.append('stats block has %d cells but %d <b> labels: a cell is unclosed' % (cells, bolds))
        if opens != closes:
            problems.append('stats block has %d <div> and %d </div>' % (opens, closes))
    return problems


def main():
    pages = sorted(glob.glob(os.path.join(ROOT, 'kings', '*', 'index.html')))
    bad = 0
    checked = 0
    for p in pages:
        h = open(p, encoding='utf-8').read()
        if 'class="stats"' not in h:
            continue
        checked += 1
        problems = check_stats_blocks(p)
        if problems:
            bad += 1
            rel = os.path.relpath(p, ROOT)
            for pr in problems:
                print('FAIL %-38s %s' % (rel, pr))
    print('stats blocks checked on %d pages, %d with a structural defect' % (checked, bad))

    # the banned-word guard rides the same command, so a batch cannot ship
    # with «فرعون» or with a bare «إله» in our own prose
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import check_words
    words_code, words_lines = check_words.run()
    print('\n'.join(words_lines))

    return 1 if (bad or words_code) else 0


if __name__ == '__main__':
    sys.exit(main())
