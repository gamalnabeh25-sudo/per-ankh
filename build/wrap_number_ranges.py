#!/usr/bin/env python3
"""Keep a number range reading in the order the reader meets it.

«ص369-370» in an Arabic sentence: the browser lays the digits in the paragraph's
direction, so the first number in the DOM sits on the right and an RTL reader meets it
first. Wrapping the range in `<span dir="ltr">` reverses that, and the reversal was
measured on the live site at 390 and 1440 by x coordinates, not by eye.

So the tree carries no wrap at all, and this tool now measures the opposite of what it
was written for: it counts the ranges that are wrapped and takes them off. The rule and
the measurement behind it are recorded at the WRAP pattern below.

It must not touch markup. The unwrap replaces a wrap with the text it holds and leaves
every other tag, comment, script and style body exactly as it was.

  python3 build/wrap_number_ranges.py --check     # count what is wrapped (0 is green)
  python3 build/wrap_number_ranges.py --apply     # take the wraps off pages and data
  python3 build/wrap_number_ranges.py --selftest  # the cases this tool must get right
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRAP_OPEN = '<span dir="ltr" style="unicode-bidi:isolate-override">'
# A wrap this script could have written, old form or new: used by --apply and by the
# identity gate to take the wrap apart again.
WRAP_JSON = re.compile(r'<span dir=\\"ltr\\"(?: style=\\"unicode-bidi:isolate-override\\")?>'
                       r'([^<]*)</span>')
RANGE_ANY = re.compile(r'^[\d\u0660-\u0669]{1,4}(?:\s*[–—-]\s*[\d\u0660-\u0669]{1,4})+$')
WRAP = re.compile(r'<span dir="ltr"(?: style="unicode-bidi:isolate-override")?>'
                  r'([\d\u0660-\u0669][^<]*)</span>')
# 23 Dec 2026: no range is wrapped, of either digit system. The rule is one rule, and it
# is measured, not argued: the first number in DOM order must be the one on the right.
# Same range, same page, both widths (beliefs/amduat «507-511», 390 and 1440): wrapped,
# 511 sits on the right and the reader meets the second number first; unwrapped, 507 sits
# on the right and the reader meets the first. Arabic-Indic behaves the same way
# (kings/079: unwrapped 19 at 275.27 and 20 at 253.44, wrapped the two swap), and so do
# BCE ranges written larger-first («٢٥٨٩–٢٥٦٦ ق.م»), which is why the rule is DOM order and
# not "the smaller number". The earlier note here justified wrapping Latin ranges with
# positions on architecture/index.html instead of with a reading test; it is withdrawn.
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


def unwrap(html):
    """Take off every wrap that holds a number range; leave every other span alone."""
    changed = 0

    def repl(m):
        nonlocal changed
        inner = m.group(1)
        if RANGE_ANY.match(inner.strip()):
            changed += 1
            return inner
        return m.group(0)

    html = WRAP.sub(repl, html)
    html = WRAP_JSON.sub(repl, html)
    return html, changed


SELFTEST = (
    # (html, expected unwraps) — a wrapped range comes off in both digit systems and in
    # the escaped form the data files carry; a date written year/month, a plain range and
    # a wrap that holds words rather than numbers are all left exactly as they are.
    ('«ص<span dir="ltr" style="unicode-bidi:isolate-override">369-370</span>»', 1),
    ('«ص<span dir="ltr">١٩–٢٠</span>»', 1),
    ('<span dir=\\"ltr\\">507-511</span>', 1),
    ('«ص256-257»', 0),
    ('«١١٣٤/٣٢–١١٢٦/٢٣ق.م»', 0),
    ('<span dir="ltr">PER ANKH</span>', 0),
)


def selftest():
    bad = 0
    for text, want in SELFTEST:
        _, got = unwrap(text)
        if got != want:
            bad += 1
            print('FAIL %-40s unwrapped %d, wanted %d' % (text[:40], got, want))
    print('unwrap selftest: %d case(s) · %d failed' % (len(SELFTEST), bad))
    return 1 if bad else 0


def data_files():
    return sorted(p for p in glob.glob(os.path.join(ROOT, 'data', '**', '*.json'), recursive=True))


def main(argv):
    if '--selftest' in argv:
        return selftest()
    apply_ = '--apply' in argv or '--restyle' in argv
    total = files_changed = 0
    for p in pages() + data_files():
        html = open(p, encoding='utf-8', errors='replace').read()
        new, n = unwrap(html)
        if n:
            files_changed += 1
            total += n
            if apply_:
                open(p, 'w', encoding='utf-8').write(new)
    print('%d wrapped range(s) across %d file(s)' % (total, files_changed))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
