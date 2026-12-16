#!/usr/bin/env python3
"""Hide a listening player that has nothing to play, and keep the page honest.

A page carries the player markup when its template does; a page carries audio
only when `audio/*.mp3` sits beside it. On 2026-12-13 167 pages had the player
and only 46 had a clip, so 121 pages showed a player whose play button started
nothing. The user's rule for those: hide the player, disable `#pp`, and leave a
disabled «التعليق الصوتي قريبًا» button so the page still says a recording is
coming rather than saying nothing at all.

  python3 build/hide_empty_players.py --check   # report what would change
  python3 build/hide_empty_players.py --apply   # change the pages
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PL = re.compile(r'<div class="pl" id="pl"[^>]*>')
PP = re.compile(r'<button class="pp" id="pp"[^>]*>')
SOON = ('<button class="lbtn" type="button" disabled aria-disabled="true" '
        'style="opacity:.6;cursor:default;display:inline-flex;align-items:center;gap:6px">'
        '<svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor" aria-hidden="true">'
        '<path d="M7 4.5v15a1 1 0 001.5.86l12-7.5a1 1 0 000-1.72l-12-7.5A1 1 0 007 4.5z"/></svg>'
        '<span>التعليق الصوتي قريبًا</span></button>')


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def has_audio(page):
    d = os.path.join(os.path.dirname(page), 'audio')
    return os.path.isdir(d) and any(f.endswith('.mp3') for f in os.listdir(d))


def fix(html):
    """The page with the player hidden and disabled, plus the «coming soon» button.

    Idempotent: a page that already carries the attribute is left alone. Without these
    two guards a second --apply appends `hidden style="display:none"` a second time and
    `disabled` again, which is how --check came to report 121 pages that needed nothing.
    """
    m = PL.search(html)
    if m and 'hidden' not in m.group(0):
        html = PL.sub(lambda m: m.group().replace('<div class="pl" id="pl"',
                                                  '<div class="pl" id="pl" hidden style="display:none"', 1), html, count=1)
    m = PP.search(html)
    if m and 'disabled' not in m.group(0):
        html = PP.sub(lambda m: m.group().replace('<button class="pp" id="pp"',
                                                  '<button class="pp" id="pp" disabled aria-disabled="true"', 1), html, count=1)
    if 'التعليق الصوتي قريبًا' not in html:
        k = html.find('<div class="tools">')
        if k >= 0:
            k += len('<div class="tools">')
            html = html[:k] + SOON + html[k:]
        else:
            m = re.search(r'</header>', html)
            if m:
                html = html[:m.end()] + SOON + html[m.end():]
    return html


def main(argv):
    apply_ = '--apply' in argv
    changed, silent = [], []
    for p in pages():
        s = open(p, encoding='utf-8', errors='replace').read()
        if '<div class="pl" id="pl"' not in s:
            continue
        if has_audio(p):
            continue
        new = fix(s)
        if new != s:
            changed.append(os.path.relpath(p, ROOT))
            if apply_:
                open(p, 'w', encoding='utf-8').write(new)
        elif 'hidden style="display:none"' not in s:
            silent.append(os.path.relpath(p, ROOT))
    verb = 'changed' if apply_ else 'would change'
    print('%d pages %s' % (len(changed), verb))
    for r in changed[:10]:
        print('   ', r)
    if silent:
        print('%d pages have a player, no audio, and no change needed' % len(silent))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
