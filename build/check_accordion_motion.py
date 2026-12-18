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

The 47 pages whose rule is cancelled by an unconditional animation:none!important
carry the rule and pass. That is a separate, documented question and this gate
does not relitigate it.

  python3 build/check_accordion_motion.py [--self-test] [paths...]
"""
import glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OPENS = '<details class="acc'
ANIM = 'animation:rv'
PLAIN = '.acc[open]>.body'
WRAPPED = '.acc[open]>.pa-sec-body>.body'
HAS_WRAPPER = '<div class="pa-sec-body">'


def check_text(text):
    """Return the list of problems in one page's markup."""
    if OPENS not in text:
        return []
    if ANIM not in text:
        return ['no animation:rv rule at all']
    if PLAIN not in text and WRAPPED not in text:
        return ['no accordion selector for the body']
    if HAS_WRAPPER in text and WRAPPED not in text:
        return ['body is wrapped in .pa-sec-body but the rule still targets .acc[open]>.body only, so it matches nothing here']
    return []


def self_test():
    ok = [
        '<details class="acc"><div class="body">x</div></details>.acc[open]>.body{animation:rv .28s ease-out}',
        '<details class="acc"><div class="pa-sec-body"><div class="body">x</div></div></details>.acc[open]>.body,.acc[open]>.pa-sec-body>.body{animation:rv .28s ease-out}',
        '<p>a page with no sections</p>',
    ]
    bad = [
        ('<details class="acc"><div class="pa-sec-body"><div class="body">x</div></div></details>.acc[open]>.body{animation:rv .28s ease-out}', 'wrapped'),
        ('<details class="acc"><div class="body">x</div></details>', 'no rule'),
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
        # King pages only: the accordion rule is theirs. The 3D viewer and the
        # king sub-pages carry their own styles and are not this gate's business.
        paths = sorted(glob.glob(os.path.join(ROOT, 'kings', '*', 'index.html')))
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
        for problem in check_text(text):
            print('FAIL %-52s %s' % (os.path.relpath(p, ROOT), problem))
            fails += 1
    print('%d page(s) open a section, %d without a working motion rule' % (pages, fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
