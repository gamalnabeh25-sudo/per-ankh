#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_audio_slots.py - a page may not offer to play a file that is not there.

The listening player is part of the page template. The audio is not: it sits beside
the page as audio/*.mp3, and a page without one still shipped the player, so the
button started nothing and the page printed «تعذر تحميل الملف الصوتي. حاول لاحقًا.»

A page is allowed to carry <audio> only when one of these is true:
  - an audio/*.mp3 sits beside it, or
  - its player is hidden and its play button is disabled, which is what
    build/hide_empty_players.py --apply writes, with the «التعليق الصوتي قريبًا» line
    that says a recording is coming instead of offering one that fails.

  python3 build/check_audio_slots.py
Exit 0 = every player has something to play or is honestly off. Exit 1 = a live player
with no file.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYER = re.compile(r'<div class="pl" id="pl"([^>]*)>')
SOON = 'التعليق الصوتي قريبًا'


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def has_audio(page):
    d = os.path.join(os.path.dirname(page), 'audio')
    return os.path.isdir(d) and any(f.endswith('.mp3') for f in os.listdir(d))


def main():
    with_audio = hidden = live = 0
    bad = []
    for p in pages():
        try:
            s = open(p, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        if '<audio' not in s:
            continue
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if has_audio(p):
            with_audio += 1
            continue
        m = PLAYER.search(s)
        off = bool(m and 'hidden' in m.group(1)) and SOON in s
        if off:
            hidden += 1
            continue
        live += 1
        bad.append(rel)
    for rel in bad[:20]:
        print('FAIL %-52s player with no audio file and not switched off' % rel)
    if len(bad) > 20:
        print('  ... and %d more' % (len(bad) - 20))
    print('audio guard: %d pages with a player · %d with a file beside them · '
          '%d switched off with no file · %d still offering to play nothing'
          % (with_audio + hidden + live, with_audio, hidden, live))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
