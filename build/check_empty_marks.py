#!/usr/bin/env python3
"""Fail on a bracket or a quote that opens and closes with nothing in it.

«( ق.م)» or «()» on a page reads to a visitor as a hole somebody forgot to fill: the
sentence promises a year, a page number or a name and hands over nothing. It is the
same class as a lost word, so it stops the deploy like a lost word does.

Three shapes are caught, all in VISIBLE text only (script and style are not text a
reader sees, and every page here carries `function(){}` and `p.remove()` in its JS):

    (  )   «  »   [  ]            — nothing inside but spaces
    (ق.م) (هـ) (سنة) (م)          — a unit with no number in front of it

    python3 build/check_empty_marks.py            # the whole tree
    python3 build/check_empty_marks.py --selftest # the guard must fail on a hole

A parenthesised gloss like «(قاعة الأعمدة)» is text, not a hole, and passes.
"""
import glob
import json
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = ('node_modules', '/assets/', '.git')
UNITS = {'', 'ق.م', 'ق. م', 'ق.م.', 'ق م', 'هـ', 'ه', 'سنة', 'سنه', 'م', 'نحو'}
# «()» بعد كلمة لاتينية اسمها دالة (split(), remove()) — كود مش نص قارئ.
HOLE = re.compile(r'(?<![A-Za-z0-9_.])\(\s*\)|«\s*»|\[\s*\]')
PAREN = re.compile(r'\(([^()]{0,10})\)')


class Text(HTMLParser):
    """Visible text only: what a reader sees, not what a script executes."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

    def text(self):
        return re.sub(r'\s+', ' ', ' '.join(self.parts))


def visible(html):
    p = Text()
    p.feed(html)
    p.close()
    return p.text()


def holes(text):
    found = {}
    for m in HOLE.finditer(text):
        found[m.start()] = m.group(0)
    for m in PAREN.finditer(text):
        inner = re.sub(r'[\u200e\u200f]', '', m.group(1)).strip()
        if m.start() and re.match(r'[A-Za-z0-9_.]', text[m.start() - 1]):
            continue                      # دالة في كود: split(), p.remove()
        if inner in UNITS and not re.search(r'[0-9٠-٩]', inner):
            found.setdefault(m.start(), m.group(0))
    return sorted(found.items())


def around(text, i, span=55):
    return text[max(0, i - span):i + span].strip()


def strings(obj):
    """قيم النصوص وحدها من JSON — المفاتيح وأسماء الحقول مش نص بيتقرأ."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, list):
        for x in obj:
            yield from strings(x)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ('id', 'url', 'slug', 'file', 'href', 'key', 'name_id'):
                continue
            yield from strings(v)


def targets():
    for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True) + \
             glob.glob(os.path.join(ROOT, 'data/**/*.json'), recursive=True):
        if any(s in p for s in SKIP):
            continue
        if os.path.basename(p).startswith('google') and p.endswith('.html'):
            continue
        yield p


def selftest():
    ok = True
    page = ('<p>منذ عهد الملك سنوسرت الثاني ( ق.م) أي في منتصف الدولة الوسطى.</p>'
            '<p>يقول نور الدين () إن سخم خت خلفه.</p>'
            '<p>وما بين «» في هذه الصفحة هو لفظ الطبعة.</p>'
            '<p>الجزء الذي يلي (قاعة الأعمدة) مفتوح.</p>'
            '<script>function draw(){st.querySelectorAll(".pin").forEach(function(p){p.remove()})}</script>')
    got = [h for _, h in holes(visible(page))]
    if len(got) != 3:
        print('SELF-TEST FAIL: three holes in the sample, found %d %r' % (len(got), got))
        ok = False
    clean = '<p>منذ عهد الملك سنوسرت الثاني (1906–1887 ق.م) أي في منتصف الدولة الوسطى.</p><p>الجزء الذي يلي (قاعة الأعمدة) مفتوح.</p>'
    if holes(visible(clean)):
        print('SELF-TEST FAIL: the clean sample reported %r' % (holes(visible(clean)),))
        ok = False
    if 'function' in visible(page):
        print('SELF-TEST FAIL: script text leaked into the visible text')
        ok = False
    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    bad = files = scanned = 0
    for p in sorted(targets()):
        if p.endswith('.json'):
            try:
                data = json.load(open(p, encoding='utf-8'))
            except (OSError, ValueError):
                continue
            text = re.sub(r'\s+', ' ', ' '.join(strings(data)))
        else:
            text = visible(open(p, encoding='utf-8', errors='ignore').read())
        scanned += 1
        hits = holes(text)
        if hits:
            files += 1
            bad += len(hits)
            rel = os.path.relpath(p, ROOT)
            for i, mark in hits[:6]:
                print('FAIL %-52s %-6r %s' % (rel, mark, around(text, i)))
    print('empty marks: %d file(s) scanned · %d file(s) with a hole · %d hole(s)'
          % (scanned, files, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
