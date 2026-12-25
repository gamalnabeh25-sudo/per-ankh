#!/usr/bin/env python3
"""Per Ankh: the listen button must not promise what already exists.

Two defects, one rule (the owner's: «اللي موجود هو اللي يتقال عليه بس»):

  1. A button whose clip exists but whose label says «التعليق الصوتي قريبًا».
     The page's own player already binds it, so it plays - while telling the
     reader to wait. Relabel it «استمع لهذا القسم», which is the wording the
     player itself uses (build/.../player: "استمع لهذا القسم" / "إيقاف مؤقت" /
     "أكمل الاستماع").
  2. A button whose clip does not exist. Remove it; never leave «قريبًا» standing.

The clip for a button with data-s="X" on page /p/ is /p/audio/X-1.mp3.

Usage: patch_audio_labels.py <tree>        (idempotent)
"""
import sys, os, re

SOON = 'التعليق الصوتي قريبًا'
LABEL = 'استمع لهذا القسم'
BTN = re.compile(r'<button class="lbtn"[^>]*>(?:(?!</button>).)*?</button>', re.S)
DS = re.compile(r'data-s="([^"]*)"')

def main(root):
    clips = set()
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.endswith('.mp3'):
                clips.add(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/'))
    relabelled = removed = pages = 0
    for dp, dn, fn in os.walk(root):
        if '.git' in dp:
            continue
        for f in fn:
            if not f.endswith('.html'):
                continue
            p = os.path.join(dp, f)
            s = open(p, encoding='utf-8').read()
            if SOON not in s:
                continue
            rel = os.path.relpath(dp, root).replace(os.sep, '/')
            rel = '' if rel == '.' else rel + '/'
            def one(m):
                nonlocal relabelled, removed
                tag = m.group(0)
                if SOON not in tag:
                    return tag
                ds = DS.search(tag)
                if ds and (rel + 'audio/' + ds.group(1) + '-1.mp3') in clips:
                    relabelled += 1
                    return tag.replace(SOON, LABEL)
                removed += 1
                return ''
            new = BTN.sub(one, s)
            if new != s:
                open(p, 'w', encoding='utf-8').write(new)
                pages += 1
    print('pages changed: %d, relabelled: %d, removed: %d' % (pages, relabelled, removed))

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
