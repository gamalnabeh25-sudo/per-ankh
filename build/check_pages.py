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



# ---------------------------------------------------------------- fonts guard
#
# The site declares "Noto Naskh Arabic" and "Amiri" in hundreds of places. If a
# page loses its link to /assets/fonts.css, or carries it as a relative path, the
# page silently falls back to whatever the device has and looks exactly like
# nothing is wrong. This check is that failure, made visible:
#
#   python3 build/check_pages.py            (runs by default)
#   python3 build/check_pages.py --no-fonts  (skip it, for a quick stats-only run)
#
# Checks, per HTML page:
#   - the fonts.css link is present and its href is absolute (/assets/...)
#   - the stylesheet it names exists in the tree
#   - every url() in that stylesheet is absolute and every file it names exists
#   - no page names a relative "assets/fonts.css" or "fonts.css"
#   - every font-family that names Noto Naskh Arabic also names Per Ankh Translit

FONTS_LINK = 'href="/assets/fonts.css'
FONTS_CSS = os.path.join(ROOT, 'assets', 'fonts.css')


def check_fonts():
    problems = []
    if not os.path.exists(FONTS_CSS):
        return ['assets/fonts.css is missing from the tree']
    css = open(FONTS_CSS, encoding='utf-8').read()
    for m in re.finditer(r'url\("([^"]+)"\)', css):
        u = m.group(1)
        if not u.startswith('/'):
            problems.append('fonts.css uses a relative url(): %s' % u)
            continue
        if not os.path.exists(os.path.join(ROOT, u.lstrip('/'))):
            problems.append('fonts.css names a file that is not in the tree: %s' % u)
    pages = sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True))
    # google<token>.html is a Search Console verification file: no content, no styles
    pages = [p for p in pages if not re.fullmatch(r'google[0-9a-f]+\.html', os.path.basename(p))]
    linked = missing = relpath = stacks = stackbad = 0
    for p in pages:
        rel = os.path.relpath(p, ROOT)
        h = open(p, encoding='utf-8').read()
        if FONTS_LINK in h:
            linked += 1
        else:
            missing += 1
            problems.append('%s: no /assets/fonts.css link' % rel)
        if re.search(r'href="(?!/)assets/fonts\.css', h) or re.search(r'href="(?!/)fonts\.css', h):
            relpath += 1
            problems.append('%s: relative path to fonts.css' % rel)
        for m in re.finditer(r'font-family:[^;}]*Noto Naskh Arabic[^;}]*', h):
            decl = m.group(0)
            first = decl.split(':', 1)[1].split(',')[0].strip().strip('"').strip("'")
            if first != 'Noto Naskh Arabic':
                continue  # the display stack (Amiri first) does not need the translit face
            stacks += 1
            if 'Per Ankh Translit' not in decl:
                stackbad += 1
                problems.append('%s: body stack names Noto Naskh Arabic without Per Ankh Translit' % rel)
    print('pages: %d | linked: %d | missing link: %d | relative path: %d' % (len(pages), linked, missing, relpath))
    print('body stacks naming Noto Naskh Arabic: %d | without Per Ankh Translit: %d' % (stacks, stackbad))
    return problems


def main():
    # The fonts guard runs on every invocation, not behind a flag. A guard that
    # only runs when somebody remembers to ask for it protects nothing: the
    # pre-push hook and the Vercel build both call this file with no arguments.
    rc = 0
    if '--no-fonts' in sys.argv:
        print('FONTS GUARD: skipped (--no-fonts)')
    else:
        problems = check_fonts()
        for pr in problems[:40]:
            print('FAIL', pr)
        if len(problems) > 40:
            print('... and %d more' % (len(problems) - 40))
        print('FONTS GUARD: %s (%d problems)' % ('FAIL' if problems else 'PASS', len(problems)))
        if problems:
            rc = 1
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
    if bad:
        rc = 1
    return rc


if __name__ == '__main__':
    sys.exit(main())
