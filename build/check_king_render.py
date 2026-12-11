#!/usr/bin/env python3
"""Diff a rendered king page against the live one, structure only.

The generator must not change the form of a king page. Narmer's live page is
the form; a rendered page may differ from it in its text and its images, and in
nothing else. This compares the two as DOM structure, with all text thrown
away, so what is left is tags, classes, ids and attributes: the shape.

    python3 build/check_king_render.py 001-narmr /tmp/rendered.html

Exit 0 when the shape matches. Exit 1 with the differences named otherwise:
classes and ids the live page has and the rendered one does not (the generator
dropped something), and the ones the rendered page invents (the generator
brought a design with it).
"""

import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_TEXT = re.compile(r'>[^<]*<')


def shape(html):
    """Tag + class + id sequence, text removed, whitespace collapsed."""
    body = html[html.lower().rfind('</head>') + 7:] if '</head>' in html.lower() else html
    body = re.sub(r'<script.*?</script>', '', body, flags=re.S)
    body = re.sub(r'<style.*?</style>', '', body, flags=re.S)
    out = []
    for m in re.finditer(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)([^>]*)>', body):
        closing, tag, attrs = m.group(1), m.group(2).lower(), m.group(3)
        if tag in ('br', 'img', 'meta', 'link', 'hr', 'source'):
            continue
        cls = re.search(r'class="([^"]*)"', attrs)
        eid = re.search(r'id="([^"]*)"', attrs)
        token = ('/' if closing else '') + tag
        if cls:
            token += '.' + '.'.join(sorted(cls.group(1).split()))
        if eid and not closing:
            token += '#' + eid.group(1)
        out.append(token)
    return out


def classes(html):
    body = html[html.lower().rfind('</head>') + 7:] if '</head>' in html.lower() else html
    got = Counter()
    for m in re.finditer(r'class="([^"]*)"', body):
        for c in m.group(1).split():
            got[c] += 1
    return got


def ids(html):
    body = html[html.lower().rfind('</head>') + 7:] if '</head>' in html.lower() else html
    return Counter(re.findall(r'id="([^"]*)"', body))


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    slug, rendered_path = argv
    live_path = os.path.join(ROOT, 'kings', slug, 'index.html')
    if not os.path.isfile(live_path):
        print('FAIL  no live page at kings/%s/index.html' % slug)
        return 1
    if not os.path.isfile(rendered_path):
        print('FAIL  no rendered file at %s' % rendered_path)
        return 1
    live = open(live_path, encoding='utf-8').read()
    new = open(rendered_path, encoding='utf-8').read()

    problems = []

    lc, nc = classes(live), classes(new)
    for c in sorted(set(lc) - set(nc)):
        problems.append('class the live page has and the render dropped: .%s (%d uses)'
                        % (c, lc[c]))
    for c in sorted(set(nc) - set(lc)):
        problems.append('class the render invents: .%s (%d uses)' % (c, nc[c]))

    li, ni = ids(live), ids(new)
    for i in sorted(set(li) - set(ni)):
        problems.append('id the live page has and the render dropped: #%s' % i)
    for i in sorted(set(ni) - set(li)):
        problems.append('id the render invents: #%s' % i)

    ls, ns = shape(live), shape(new)
    if ls != ns:
        sm = __import__('difflib').SequenceMatcher(None, ls, ns)
        shown = 0
        for op, a1, a2, b1, b2 in sm.get_opcodes():
            if op == 'equal':
                continue
            problems.append('structure %s: live %s | render %s'
                            % (op, ' '.join(ls[a1:a2][:6]) or '-', ' '.join(ns[b1:b2][:6]) or '-'))
            shown += 1
            if shown >= 8:
                problems.append('... more structural differences not listed')
                break

    if problems:
        for p in problems:
            print('FAIL  ' + p)
        print('%d difference(s) between kings/%s/ and %s' % (len(problems), slug, rendered_path))
        return 1

    print('OK  kings/%s/ and %s have the same structure, %d elements, %d classes'
          % (slug, rendered_path, len(ls), len(lc)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
