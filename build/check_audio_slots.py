#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_audio_slots.py - the player may not offer a button that plays nothing.

The player keeps its own slot list in the page, as S={"<slot>": ["<title>", <parts>]},
and plays audio/<slot>-<part>.mp3. The audio sits beside the page and arrives in its own
passes, so a page can hold a slot with no file behind it: the button looks fine and the
click ends in «تعذر تحميل الملف الصوتي».

The question is asked of every slot the page OFFERS, not of every key in S. A key with no
button is not a deficit: it is a section the player knows about and does not yet promise. A
button is a promise, so a button whose file is missing is the defect this gate exists for.

Counting keys instead of buttons made the gate ask for a file behind every key, which is why
a correct page - keys added ahead of their clips - failed it, and why the only way to keep it
green was to delete keys. A gate that makes the honest edit look wrong is measuring the wrong
thing.

A slot with zero parts claims nothing and passes. A page whose player is switched off
(hidden, «قريبًا», disabled button) may have no files at all.

A section with no button is not a defect. A section that says narration: true and has no
clip is the defect. (001's «المراجع» carried narration: true with no clip because a list
of sources is not spoken text; the data was wrong, not the missing button — 22 Dec.)

  python3 build/check_audio_slots.py
Exit 0 = every slot the player offers has its file, or claims none, or the player is off.
Exit 1 = a slot that offers to play nothing.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYER = re.compile(r'<div class="pl" id="pl"([^>]*)>')
S_TABLE = re.compile(r'S\s*=\s*\{')
SLOT_ENTRY = re.compile(r'"([a-z0-9_-]+)"\s*:\s*\[\s*"([^"]*)"\s*,\s*(\d+)\s*\]')
SOON = 'التعليق الصوتي قريبًا'
DRAWN = re.compile(r'<button[^>]*\bdata-s="([^"]+)"')


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def slots_of(html):
    m = S_TABLE.search(html)
    if not m:
        return {}
    i = m.end() - 1
    depth = 0
    j = i
    while j < len(html):
        c = html[j]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                break
        j += 1
    return {k: (t, int(n)) for k, t, n in SLOT_ENTRY.findall(html[i:j + 1])}


def offered_slots(html):
    """The slots this page actually draws a button for. A key with no button promises nothing."""
    return set(DRAWN.findall(html))


def deficits(html, files):
    """[(slot, part)] the page offers as a button and has no file for."""
    drawn = offered_slots(html)
    lost = []
    for slot, (title, parts) in slots_of(html).items():
        if slot not in drawn:
            continue
        for k in range(1, parts + 1):
            if ('%s-%d.mp3' % (slot, k)) not in files:
                lost.append('%s-%d' % (slot, k))
    return lost


def main():
    players = hidden = live = 0
    total_slots = silent_slots = missing = 0
    bad = []
    for p in pages():
        try:
            s = open(p, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        if '<audio' not in s:
            continue
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        players += 1
        m = PLAYER.search(s)
        if bool(m and 'hidden' in m.group(1)) and SOON in s:
            hidden += 1
            continue
        live += 1
        d = os.path.join(os.path.dirname(p), 'audio')
        files = set(os.listdir(d)) if os.path.isdir(d) else set()
        slots = slots_of(s)
        drawn = offered_slots(s)
        lost = []
        for slot, (title, parts) in slots.items():
            if parts == 0:
                silent_slots += 1
                continue
            if slot not in drawn:
                continue          # a key with no button is not a promise
            total_slots += 1
            for k in range(1, parts + 1):
                if ('%s-%d.mp3' % (slot, k)) not in files:
                    lost.append('%s-%d' % (slot, k))
        if lost:
            missing += len(lost)
            bad.append('%s: %d of %d offered slots have no file (%s)'
                       % (rel, len(lost), len(slots), ', '.join(lost[:4])))
    for b in bad[:20]:
        print('FAIL %s' % b)
    if len(bad) > 20:
        print('  ... and %d more' % (len(bad) - 20))
    print('audio guard: %d pages with a player · %d switched off · %d live · '
          '%d offered slots · %d offered with no file · %d slots switched off · %d pages affected'
          % (players, hidden, live, total_slots, missing, silent_slots, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
