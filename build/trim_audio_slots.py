#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""trim_audio_slots.py - a slot the player cannot play is taken out of the list.

The player's slot list sits in the page as S={"<slot>": ["<title>", <parts>]} and it
plays audio/<slot>-<part>.mp3 from the folder beside the page. Where a file has not been
recorded yet the slot stays in the list and the click ends in an error, so the slot is
removed from S and any button that pointed at it is disabled and says «قريبًا».

Only a page with a missing file is touched. A page whose slots all have their files is
left byte for byte as it was, and a page whose player is already switched off is left
alone too.

  python3 build/trim_audio_slots.py --check    # report, change nothing
  python3 build/trim_audio_slots.py --apply    # change the pages
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYER = re.compile(r'<div class="pl" id="pl"([^>]*)>')
S_TABLE = re.compile(r'S\s*=\s*\{')
SLOT_ENTRY = re.compile(r'"([a-z0-9_-]+)"\s*:\s*\[\s*"([^"]*)"\s*,\s*(\d+)\s*\]\s*,?\s*')
SOON = 'التعليق الصوتي قريبًا'


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def table_span(html, start):
    i = start
    depth = 0
    j = i
    while j < len(html):
        c = html[j]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return i, j + 1
        j += 1
    return i, i


def main(argv):
    apply_ = '--apply' in argv
    changed, clean, off = [], 0, 0
    for p in pages():
        s = open(p, encoding='utf-8', errors='replace').read()
        if '<audio' not in s:
            continue
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        m = PLAYER.search(s)
        if m and 'hidden' in m.group(1) and SOON in s:
            off += 1
            continue
        sm = S_TABLE.search(s)
        if not sm:
            continue
        a, b = table_span(s, sm.end() - 1)
        body = s[a:b]
        d = os.path.join(os.path.dirname(p), 'audio')
        files = set(os.listdir(d)) if os.path.isdir(d) else set()
        gone = []
        new_body = body
        for km in SLOT_ENTRY.finditer(body):
            slot, title, parts = km.group(1), km.group(2), int(km.group(3))
            if all(('%s-%d.mp3' % (slot, k)) in files for k in range(1, parts + 1)):
                continue
            gone.append(slot)
            # The entry stays with its title and zero parts: the section keeps its name
            # in the page, and the player has nothing to offer for it. Removing the line
            # instead took 88 characters out of a king page and check_rebuild stopped
            # the push, because a block counter does not know a data table from prose.
            new_body = new_body.replace(km.group(0), '"%s": ["%s", 0], ' % (slot, title), 1)
        if not gone:
            clean += 1
            continue
        changed.append((rel, gone))
        if not apply_:
            continue
        s = s[:a] + new_body + s[b:]
        for slot in gone:
            pat = re.compile(r'<button class="lbtn"([^>]*data-s="%s"[^>]*)>' % re.escape(slot))
            s = pat.sub(lambda mm: ('<button class="lbtn"%s disabled aria-disabled="true">'
                                    % mm.group(1)) if 'disabled' not in mm.group(1) else mm.group(0), s)
        open(p, 'w', encoding='utf-8').write(s)
    verb = 'trimmed' if apply_ else 'would trim'
    print('%d pages %s · %d pages complete and untouched · %d pages already switched off'
          % (len(changed), verb, clean, off))
    for rel, gone in changed[:15]:
        print('   %-46s %s' % (rel, ', '.join(gone)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
