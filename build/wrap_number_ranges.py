#!/usr/bin/env python3
"""Keep a number range reading left to right inside an Arabic sentence.

«ص369-370» renders as ٣٧٠ on the left of ٣٦٩: in RTL text the browser lays a run of
digits joined by a hyphen right to left, so the smaller number appears second. The
mechanism was measured on the live site at 390 and 1440 (by x coordinates, not by
eye). The fix is the one this site already uses for Latin text: an explicit
`<span dir="ltr">` in the markup, visible in the source, never a hidden control
character.

A page citation is written without a space: «(ص256-257)». The character before the
number is an Arabic letter, so a boundary that rejects any word character rejected
exactly the citations this is for. The boundary now rejects only a digit or a Latin
letter, which is what would make the run part of a bigger number or a code.

It must not touch markup. So it walks the HTML, skips tags, comments, script and
style bodies, and wraps only digit ranges that sit in text:

    <span dir="ltr" style="unicode-bidi:isolate-override">369-370</span>

The style is not decoration. dir="ltr" alone puts Latin digits in the written
order and leaves Arabic-Indic digits (٠-٩) reversed: they are Arabic numbers,
the hyphen between them resolves as a right-to-left neighbour, and the two runs
swap. Measured in Chrome and Firefox, same result in both. isolate-override
pins the run to the element's own direction, which is what the reader sees.

  python3 build/wrap_number_ranges.py --check     # count what would change
  python3 build/wrap_number_ranges.py --apply     # change the pages
  python3 build/wrap_number_ranges.py --restyle   # upgrade plain wraps in place
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRAP_OPEN = '<span dir="ltr" style="unicode-bidi:isolate-override">'
# A wrap this script could have written, old form or new: used by --restyle and
# by the identity gate to take the wrap apart again.
WRAP = re.compile(r'<span dir="ltr"(?: style="unicode-bidi:isolate-override")?>'
                  r'([\d\u0660-\u0669][^<]*)</span>')
# 22 Dec 2026: an Arabic-Indic range is NOT wrapped. Measured by x coordinates, not by
# eye, on kings/079-rmsys-alraba at 390 and 1440: unwrapped left(19)=275.27 and
# left(20)=253.44, so 19 sits on the right and an RTL reader meets the smaller number
# first; wrapped, left(19)=253.45 and left(20)=275.64, so the two numbers swap and the
# reader meets 20 first. The old pattern also took a left-to-right scan of the line as the
# reading order, which is the opposite of how an Arabic page is read, so it asked for a
# change that produced the defect it was meant to remove. Latin ranges are still wrapped:
# the same measurement on architecture/index.html gives 221 at 246.69 wrapped against
# 282.14 unwrapped, which is the case the wrap was written for.
# A number glued to a slash is part of a date, not a page range: «١١٣٤/٣٢–١١٢٦/٢٣» is
# one expression of year/month on either side of the dash, and wrapping the middle of
# it split the expression in three on kings/143, 144 and 145 (22 Dec). The guard is on
# both sides, so neither end of a range may touch a slash.
RANGE = re.compile(r'(?<![0-9A-Za-z_/])'
                   r'([0-9]{1,4}(?:\s*[–—-]\s*[0-9]{1,4})+)'
                   r'(?![0-9A-Za-z_/])')
SPLIT = re.compile(r'(<(script|style)\b[^>]*>.*?</\2\s*>|<!--.*?-->|<[^>]*>)', re.S | re.I)

# «ص248 — 19 سنة» is a page number and an age, not a range. 82069fdb unwrapped it by hand
# because the wrap had invented a range out of a page and a lifespan, and this rule keeps
# the tool from wrapping it back. The test is on the words around the match, because those
# words are what make it a page-plus-age rather than two numbers joined by a dash: a
# citation on the left (ص/صفحة) or a unit of time on the right (سنة/عام).
PAGE_LEFT = re.compile(r'(?:^|[\s(«"])(?:ص|صفحة)\s*$')
AGE_RIGHT = re.compile(r'\s*(?:سنة|سنوات|سنه|عام|عاما|عامًا)')


def exempt(seg, m):
    left = seg[max(0, m.start() - 14):m.start()]
    right = seg[m.end():m.end() + 14]
    # Only the right side decides: «ص248 — 19 سنة» is a page and an age, while «ص248 — 251»
    # is two page numbers and a real range. Exempting on the citation alone would swallow it.
    return bool(AGE_RIGHT.match(right))


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def wrap(html):
    """Wrap every digit range that is text, leaving every tag alone.

    Idempotent: a range already inside <span dir="ltr"> is left as it is.
    """
    out, changed, pos = [], 0, 0
    # A range inside dir="ltr" is already protected from the bidi run around it, and that is
    # the whole reason the wrap exists: wrapping it again would flip a BCE year range written
    # larger-first (1985-1773 on dynasties/12) and change what it says. The state is a stack,
    # not a flag, because a protected span can hold spans of its own and the first </span> is
    # then not the one that ends the protection.
    stack = []

    def emit_text(seg):
        nonlocal changed
        if stack:
            out.append(seg)
            return
        def repl(m):
            nonlocal changed
            if exempt(seg, m):
                return m.group(0)
            changed += 1
            return WRAP_OPEN + m.group(1) + '</span>'
        # subn counts a match even when the replacement is the text itself, so an exempted
        # range was counted as a wrap: the tree read "1 range" while nothing was wrapped.
        out.append(RANGE.sub(repl, seg))

    for m in SPLIT.finditer(html):
        emit_text(html[pos:m.start()])
        tag = m.group(0)
        out.append(tag)
        low = tag.lower()
        if tag in ('<span dir="ltr">', WRAP_OPEN) or low.startswith('<bdi'):
            stack.append('wrap')
        elif low.startswith('<span') or low.startswith('<bdi'):
            if stack:
                stack.append('inner')
        elif low.startswith('</span') or low.startswith('</bdi'):
            if stack:
                stack.pop()
        pos = m.end()
    emit_text(html[pos:])
    return ''.join(out), changed


SELFTEST = (
    # (text, expected wraps) — the two shapes that must be wrapped, and the three that
    # must not: an Arabic-Indic range reads correctly unwrapped, and a date written
    # year/month is one expression, not three numbers.
    ('«ص256-257»', 1),
    ('ص(369-370)', 1),
    ('«ص١٩–٢٠»', 0),
    ('«١١٣٤/٣٢–١١٢٦/٢٣ق.م»', 0),
    ('«١١٢٦/٢٣–١١٢٥/٢١»', 0),
    ('«١١٠٧/٠٣–١٠٩٩/١٠٣»', 0),
    ('«ج6 ص31–33»', 1),
)


def selftest():
    bad = 0
    for text, want in SELFTEST:
        _, got = wrap(text)
        if got != want:
            bad += 1
            print('FAIL %-28s wrapped %d, wanted %d' % (text, got, want))
    print('wrap selftest: %d case(s) · %d failed' % (len(SELFTEST), bad))
    return 1 if bad else 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    restyle = '--restyle' in argv
    apply_ = '--apply' in argv or restyle
    total = pages_changed = 0
    for p in pages():
        html = open(p, encoding='utf-8', errors='replace').read()
        if restyle:
            # Take the old plain wrap apart first, so an existing span is upgraded
            # to the styled one instead of being left as it is.
            html = WRAP.sub(r'\1', html)
        new, n = wrap(html)
        if n:
            pages_changed += 1
            total += n
            if apply_:
                open(p, 'w', encoding='utf-8').write(new)
    print('%d ranges %s across %d pages' % (total, 'wrapped' if apply_ else 'would be wrapped', pages_changed))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
