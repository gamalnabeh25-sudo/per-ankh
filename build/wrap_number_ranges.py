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

    <span dir="ltr">369-370</span>

  python3 build/wrap_number_ranges.py --check     # count what would change
  python3 build/wrap_number_ranges.py --apply     # change the pages
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANGE = re.compile(r'(?<![\u0660-\u0669\dA-Za-z_])'
                   r'([\u0660-\u0669\d]{1,4}(?:\s*[–—-]\s*[\u0660-\u0669\d]{1,4})+)'
                   r'(?![\u0660-\u0669\dA-Za-z_])')
SPLIT = re.compile(r'(<(script|style)\b[^>]*>.*?</\2\s*>|<!--.*?-->|<[^>]*>)', re.S | re.I)


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def wrap(html):
    """Wrap every digit range that is text, leaving every tag alone.

    Idempotent: a range already inside <span dir="ltr"> is left as it is.
    """
    out, changed, pos = [], 0, 0
    inside = False

    def emit_text(seg):
        nonlocal changed
        if inside:
            out.append(seg)
            return
        new, n = RANGE.subn(lambda m: '<span dir="ltr">%s</span>' % m.group(1), seg)
        changed += n
        out.append(new)

    for m in SPLIT.finditer(html):
        emit_text(html[pos:m.start()])
        tag = m.group(0)
        out.append(tag)
        if tag == '<span dir="ltr">':
            inside = True
        elif tag == '</span>':
            inside = False
        pos = m.end()
    emit_text(html[pos:])
    return ''.join(out), changed


def main(argv):
    apply_ = '--apply' in argv
    total = pages_changed = 0
    for p in pages():
        html = open(p, encoding='utf-8', errors='replace').read()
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
