#!/usr/bin/env python3
"""A page carrying the shared header must carry the base theme block.

The theme block is the inline <style> whose first rule is
:root{color-scheme:dark;--bg:#071321 ...}. It sets the body colour, the body
font and the colour variables the header and page stylesheets read. Forty-five
pages carried #pash and the header stylesheets without it, so they rendered
black text on the dark page background in the browser's fallback serif; one
king page also overflowed 8px at 390 wide because nothing reset the box model.
"""
import glob
import sys

MARK = ':root{color-scheme:dark;--bg:#071321;--panel:#10263b;--gold:#d8b56b'
HEADER = 'id="pash"'

bad = []
checked = 0
for path in sorted(glob.glob('**/index.html', recursive=True) + glob.glob('*.html')):
    src = open(path, encoding='utf-8', errors='replace').read()
    if HEADER not in src:
        continue
    checked += 1
    if MARK not in src:
        line = src[:src.find(HEADER)].count('\n') + 1
        bad.append((path, line))

for path, line in bad:
    print('MISSING THEME BLOCK %s:%d' % (path, line))
print('pages carrying the shared header: %d | missing the theme block: %d' % (checked, len(bad)))
sys.exit(1 if bad else 0)
