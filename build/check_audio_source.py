#!/usr/bin/env python3
"""An audio element must have a file behind it, or the player must be honest.

Ten pages showed a working player with no source: the bar was visible, the play button
enabled, audio src empty, and pressing play changed nothing. A player that promises and does
nothing is worse than a «قريبًا» label, which at least tells the truth.

Rule: a page carrying <audio id="au"> must either have an audio directory with at least one
.mp3 next to it, or carry the player hidden and its play button disabled with aria-disabled.
"""
import glob
import os
import re
import sys

bad = []
checked = 0
for path in sorted(glob.glob('**/index.html', recursive=True) + glob.glob('*.html')):
    src = open(path, encoding='utf-8', errors='replace').read()
    if '<audio id="au"' not in src:
        continue
    checked += 1
    d = os.path.dirname(path)
    has_file = os.path.isdir(os.path.join(d, 'audio')) and any(
        f.endswith('.mp3') for f in os.listdir(os.path.join(d, 'audio')))
    if has_file:
        continue
    m = re.search(r'<div class="pl" id="pl"([^>]*)>', src)
    hidden = bool(m and ' hidden' in m.group(1))
    pp = re.search(r'<button class="pp" id="pp"([^>]*)>', src)
    disabled = bool(pp and 'disabled' in pp.group(1) and 'aria-disabled' in pp.group(1))
    if not (hidden and disabled):
        line = src[:src.find('<audio')].count('\n') + 1
        bad.append((path, line, hidden, disabled))

for path, line, hidden, disabled in bad:
    print('PLAYER WITHOUT SOURCE %s:%d (hidden=%s disabled=%s)' % (path, line, hidden, disabled))
print('pages with a player: %d | empty players that still look live: %d' % (checked, len(bad)))
sys.exit(1 if bad else 0)
