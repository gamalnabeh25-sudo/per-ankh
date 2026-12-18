#!/usr/bin/env python3
"""Refuse a page whose tags do not close.

On 2026-12-13 the same image pass that broke 78 heads also left <picture>
elements open on pages in `beliefs/`, with a <summary> nested inside one. An
unclosed <picture> is not a cosmetic defect: the browser builds the rest of the
page inside it, so sections, accordions and text land in the wrong place.

This gate walks every tag in a page and reports:

  * an element left open at the end of the page (<picture>, <div>, <section>, ...)
  * a </x> that closes an element that was never opened, or closes the wrong one
  * a <summary> inside a <picture> (a summary is an accordion header, not an image caption)

Void elements (br, img, meta, link, source, input, ...) never open a scope, and
an optional-end-tag element (p, li, td, ...) is closed by the next sibling that
ends it, so neither is reported.

  python3 build/check_tag_closure.py [--self-test] [paths...]
"""
import glob, os, re, sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta',
        'param', 'source', 'track', 'wbr'}
# Elements whose end tag may be omitted; the browser closes them on its own.
OPTIONAL = {'p', 'li', 'dt', 'dd', 'tr', 'td', 'th', 'thead', 'tbody', 'tfoot',
            'option', 'optgroup', 'colgroup', 'rt', 'rp'}
RAW_TEXT = {'script', 'style'}

TAG = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9-]*)((?:[^>"\']|"[^"]*"|\'[^\']*\')*)>')


def defects(html):
    # Script and style bodies are not markup: the page's own JavaScript contains
    # strings like '<s' and '</div>', and parsing them as tags made this gate
    # report 168 healthy pages as broken on the first run.
    html = re.sub(r'(<(script|style)\b[^>]*>).*?(</\2\s*>)', r'\1\3', html, flags=re.S | re.I)
    out = []
    stack = []          # (name, offset)
    for m in TAG.finditer(html):
        closing, name = m.group(1) == '/', m.group(2).lower()
        # A self-closing tag opens nothing: <path d="..."/> inside an SVG icon is
        # the normal case on every page here, and treating it as open made this
        # gate report 184 pages as broken on the first run.
        if name in VOID or m.group(3).rstrip().endswith('/'):
            continue
        if closing:
            if not stack:
                out.append(('stray close', '</%s> at offset %d' % (name, m.start())))
                continue
            # pop optional elements the browser would have closed already
            while stack and stack[-1][0] in OPTIONAL and stack[-1][0] != name:
                stack.pop()
            if not stack:
                out.append(('stray close', '</%s> at offset %d' % (name, m.start())))
            elif stack[-1][0] != name:
                out.append(('mismatched close',
                            '</%s> at offset %d closes <%s> opened at %d'
                            % (name, m.start(), stack[-1][0], stack[-1][1])))
                # resynchronise: drop the elements above the matching name, if any
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == name:
                        del stack[i:]
                        break
            else:
                stack.pop()
        else:
            if name == 'summary' and any(n == 'picture' for n, _ in stack):
                out.append(('summary in picture', '<summary> at offset %d' % m.start()))
            stack.append((name, m.start()))
    for name, pos in stack:
        if name in OPTIONAL:
            continue
        out.append(('unclosed', '<%s> opened at offset %d never closes' % (name, pos)))
    return out


def scan(paths):
    broken, seen = [], 0
    for p in paths:
        try:
            html = open(p, encoding='utf-8', errors='replace').read()
        except OSError as e:
            broken.append((p, [('unreadable', str(e))]))
            continue
        seen += 1
        d = defects(html)
        if d:
            broken.append((p, d))
    return seen, broken


def self_test():
    ok = True
    good = ('<!doctype html><html><head><title>t</title></head><body>'
            '<picture><source srcset="a.webp"><img src="a.jpg" alt=""></picture>'
            '<details><summary>عنوان</summary><p>نص</p></details></body></html>')
    cases = [
        ('closed picture and summary', good, 0),
        ('picture never closed', good.replace('</picture>', ''), 2),
        ('summary inside picture', good.replace('<summary>عنوان</summary>',
         '<picture><summary>عنوان</summary></picture>'), 1),
        ('stray close', good.replace('</body>', '</section></body>'), 1),
    ]
    for name, html, want in cases:
        got = len(defects(html))
        print('%-4s %-32s flagged %d (wanted %d)' % ('PASS' if got == want else 'FAIL', name, got, want))
        ok = ok and got == want
    return 0 if ok else 1


def load_baseline(argv):
    """Paths with a defect that predates the gate: listed by hand, never inferred.

    Every line carries its owner and the date it must be fixed by:

        <path>  <gate>  <symptom>  | owner: <todo-id or agent-id> | by: YYYY-MM-DD

    A line without both is a defect nobody has taken: it is reported as BASELINE
    UNOWNED on every run, and with --strict-baseline it is not a baseline at all, so
    the gate fails on it. A line past its by date is reported as BASELINE EXPIRED and
    is dropped from the baseline, so the gate fails on the defect it was hiding until
    the defect is fixed or the date is renewed with a written reason in the file.
    """
    known = set()
    declared = set()
    strict = '--strict-baseline' in argv
    today = time.strftime('%Y-%m-%d')
    if '--baseline' in argv:
        p = argv[argv.index('--baseline') + 1]
        for line in open(p, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            head, _, meta = line.partition('|')
            words = head.split()
            if not words:
                continue
            path = words[0]
            # Two formats live in this file: «path  gate  symptom | owner: .. | by: ..»
            # and the older «path  check_rebuild  stray </article> ...». The path is the
            # first word in both, so a line without owner/by still declares a defect.
            owner = by = renewed = ''
            for part in meta.split('|'):
                part = part.strip()
                if part.startswith('owner:'):
                    owner = part[len('owner:'):].strip()
                elif part.startswith('by:'):
                    by = part[len('by:'):].strip()
                elif part.startswith('renewed:'):
                    renewed = part[len('renewed:'):].strip()
            if renewed:
                rdate = renewed.split()[0] if renewed.split() else ''
                reason = renewed[len(rdate):].strip()
                if not reason:
                    print('BASELINE RENEWAL WITHOUT REASON %-30s by: %s' % (path, by or '(none)'))
                elif rdate:
                    print('BASELINE RENEWED %-42s by: %s -> %s  reason: %s' % (path, by or '(none)', rdate, reason))
                    by = rdate
            if by and by < today:
                print('BASELINE EXPIRED %-42s by: %s  owner: %s' % (path, by, owner or '(none)'))
                continue
            if not owner or not by:
                print('BASELINE UNOWNED %-42s no owner/by: a defect nobody has taken' % path)
                if strict:
                    continue
            declared.add(path)
            known.add(path)
    return known, declared


def main(argv):
    if '--self-test' in argv:
        return self_test()
    # The value after --baseline is not a page path.
    paths = [a for i, a in enumerate(argv)
             if not a.startswith('--') and not (i and argv[i - 1] == '--baseline')]
    if not paths:
        paths = [p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                 if '/node_modules/' not in p and '/.git/' not in p]
    known, declared = load_baseline(argv)
    # Every page is scanned. The baseline used to be subtracted from the scan and from
    # the count, so the line read «290 pages checked, 0 with a tag that does not close»
    # while five pages were broken: the summary removed the very pages it was about.
    seen, broken = scan(sorted(paths))
    broken_rel = set()
    known_n = new_n = 0
    for p, ds in broken:
        rel = os.path.relpath(p, ROOT) if os.path.isabs(p) else p
        broken_rel.add(rel)
        if rel in known:
            known_n += 1
            print('KNOWN %-42s %-18s %s' % (rel, ds[0][0], ds[0][1]))
            continue
        new_n += 1
        for kind, detail in ds[:3]:
            print('FAIL %-42s %-18s %s' % (rel, kind, detail))
    stale = sorted(declared - broken_rel)
    for rel in stale:
        print('STALE %-42s listed as broken, no longer is: remove the line' % rel)
    print('\n%d checked \u00b7 %d known \u00b7 %d new%s'
          % (seen, known_n, new_n, (' \u00b7 %d stale' % len(stale)) if stale else ''))
    return 1 if (new_n or stale) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
