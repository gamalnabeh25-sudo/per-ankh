#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_audio_slots.py - the player may not list a clip that is not there.

The player keeps its own slot list in the page, as S={"<slot>": ["<title>", <parts>]},
and plays audio/<slot>-<part>.mp3. The audio sits beside the page and arrives in its own
passes, so a page can hold a slot with no file behind it: the button looks fine and the
click ends in «تعذر تحميل الملف الصوتي».

The question is asked of every slot, not of the page: for each slot in S, every part it
claims must exist as audio/<slot>-<part>.mp3. A slot with zero parts claims nothing and
passes. A page whose player is switched off (hidden, «قريبًا», disabled button) may have
no files at all.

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
        lost = []
        for slot, (title, parts) in slots.items():
            total_slots += 1
            if parts == 0:
                silent_slots += 1
                continue
            for k in range(1, parts + 1):
                if ('%s-%d.mp3' % (slot, k)) not in files:
                    lost.append('%s-%d' % (slot, k))
        if lost:
            missing += len(lost)
            bad.append('%s: %d of %d slots have no file (%s)'
                       % (rel, len(lost), len(slots), ', '.join(lost[:4])))
    for b in bad[:20]:
        print('FAIL %s' % b)
    if len(bad) > 20:
        print('  ... and %d more' % (len(bad) - 20))
    print('audio guard: %d pages with a player · %d switched off · %d live · '
          '%d slots · %d claimed with no file · %d slots switched off · %d pages affected'
          % (players, hidden, live, total_slots, missing, silent_slots, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
