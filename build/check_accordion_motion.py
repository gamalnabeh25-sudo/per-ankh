#!/usr/bin/env python3
"""Refuse a page that opens a section but has lost the motion rule.

A king page opens its sections with the stylesheet's own rule:

    .acc[open]>.body{animation:rv .28s ease-out}

On the 119 king pages built with the newer section markup the body sits inside
<div class="pa-sec-body">, so that child selector matches nothing and the rule
never runs. c19c920d added a second selector to those pages:

    .acc[open]>.body,.acc[open]>.pa-sec-body>.body{animation:rv .28s ease-out}

One day later, 2026-12-17, kings/138-nb-eyraw-althany lost it again: 2beeefd3
took another branch's version of the page whole, and that version predated
c19c920d. The page went silent and nothing failed. That is the shape of every
silent loss on this site - a merge that takes a page whole does not merge what
was on it.

A patch repairs a page. A gate holds a state. This gate holds the state:

  * a page that opens a section must carry the rule
  * a page whose body is wrapped in .pa-sec-body must carry the wrapped
    selector, because on those pages the plain selector matches nothing

It also refuses the cancelling rule: an unconditional `.acc[open]>.body
{animation:none}` on any page that opens a section. 47 pages carried one with no
media query around it; it cancelled the motion, nothing recorded why, and it was
removed on 2026-12-18. The reduced-motion block is @media and stays untouched.

  python3 build/check_accordion_motion.py [--self-test] [paths...]
"""
import glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OPENS = '<details class="acc'
ANIM = 'animation:rv'
PLAIN = '.acc[open]>.body'
WRAPPED = '.acc[open]>.pa-sec-body>.body'
HAS_WRAPPER = '<div class="pa-sec-body">'

KILLER = '.acc[open]>.body{animation:none'


def strip_media(text):
    """Return the text with every balanced @media block removed.

    What is left is unconditional. A rule found there applies at every width.
    """
    out = []
    i = 0
    n = len(text)
    while i < n:
        j = text.find('@media', i)
        if j < 0:
            out.append(text[i:])
            break
        out.append(text[i:j])
        k = text.find('{', j)
        if k < 0:
            out.append(text[j:])
            break
        depth = 0
        m = k
        while m < n:
            if text[m] == '{':
                depth += 1
            elif text[m] == '}':
                depth -= 1
                if depth == 0:
                    break
            m += 1
        i = m + 1
    return ''.join(out)


def check_text(text, strict=True):
    """Return the list of problems in one page's markup.

    strict: the page must also carry a working rule. Only the king pages are
    held to that; the standalone viewer documents carry their own styling and
    are checked for the cancelling rule alone.
    """
    if OPENS not in text:
        return []
    problems = []
    if strict:
        if ANIM not in text:
            problems.append('no animation:rv rule at all')
        elif PLAIN not in text and WRAPPED not in text:
            problems.append('no accordion selector for the body')
        elif HAS_WRAPPER in text and WRAPPED not in text:
            problems.append('body is wrapped in .pa-sec-body but the rule still targets .acc[open]>.body only, so it matches nothing here')
    if KILLER in strip_media(text):
        problems.append('an unconditional .acc[open]>.body{animation:none cancels the motion; keep it inside @media if it is needed')
    return problems


def self_test():
    ok = [
        '<details class="acc"><div class="body">x</div></details>.acc[open]>.body{animation:rv .28s ease-out}',
        '<details class="acc"><div class="pa-sec-body"><div class="body">x</div></div></details>.acc[open]>.body,.acc[open]>.pa-sec-body>.body{animation:rv .28s ease-out}',
        '<p>a page with no sections</p>',
        ('<details class="acc"><div class="body">x</div></details>.acc[open]>.body{animation:rv .28s ease-out}'
         '@media(prefers-reduced-motion:reduce){.acc[open]>.body{animation:none}}'),
    ]
    bad = [
        ('<details class="acc"><div class="pa-sec-body"><div class="body">x</div></div></details>.acc[open]>.body{animation:rv .28s ease-out}', 'wrapped'),
        ('<details class="acc"><div class="body">x</div></details>', 'no rule'),
        ('<details class="acc"><div class="body">x</div></details>.acc[open]>.body{animation:rv .28s ease-out}'
         '.acc[open]>.body{animation:none!important}', 'unconditional animation:none'),
    ]
    fails = 0
    for t in ok:
        if check_text(t):
            print('SELF-TEST FAIL: a good page was rejected:', check_text(t))
            fails += 1
    for t, why in bad:
        if not check_text(t):
            print('SELF-TEST FAIL: a bad page was accepted:', why)
            fails += 1
    print('self-test: %d good, %d bad, %d failures' % (len(ok), len(bad), fails))
    return 1 if fails else 0


def main(argv):
    if '--self-test' in argv:
        return self_test()
    paths = [a for a in argv if not a.startswith('-')]
    if not paths:
        paths = sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True))
    pages = 0
    fails = 0
    for p in paths:
        try:
            text = open(p, encoding='utf-8').read()
        except OSError as e:
            print('FAIL %-52s cannot read: %s' % (os.path.relpath(p, ROOT), e))
            fails += 1
            continue
        if OPENS not in text:
            continue
        pages += 1
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        king_page = rel.startswith('kings/') and rel.count('/') == 2
        for problem in check_text(text, strict=king_page):
            print('FAIL %-52s %s' % (os.path.relpath(p, ROOT), problem))
            fails += 1
    print('%d page(s) open a section, %d without a working motion rule' % (pages, fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
