#!/usr/bin/env python3
"""Per Ankh: remove Arabic tashkeel from page text (content rule: tashkeel is for
the audio script, not for page text).

Strips marks from: text nodes, display attributes (title/alt/aria-label/placeholder/
content/data-*-note) and JS string literals inside <script>.

Protects, byte for byte:
  * the founder block, the community block and the footer (owner's protected area)
  * any literal string listed in SCHOLAR_QUOTES (direct quotations of a scholar)

Usage: patch_tashkeel_strip.py <root> <page> [<page> ...]
Idempotent.
"""
import sys, os, re

MARK = re.compile('[\u064B-\u0652\u0670]')
PROTECTED_IDS = ('about', 'about-project', 'community-hub', 'perankh-footer', 'creator', 'founder')
# Exact quotations of a scholar: marks stay. Add the sentence verbatim, no marks stripped.
SCHOLAR_QUOTES = ()

SCRIPT = re.compile(r'(<script\b[^>]*>)(.*?)(</script>)', re.S | re.I)
STYLE = re.compile(r'(<style\b[^>]*>)(.*?)(</style>)', re.S | re.I)
TAG = re.compile(r'<[^>]+>')
JS_STR = re.compile(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`\\]|\\.)*)`')
ATTR = re.compile(r'([\w:-]+)(\s*=\s*")([^"]*)(")')
TEXT_ATTRS = {'title', 'alt', 'aria-label', 'placeholder', 'content'}

def protected_ranges(html):
    """Byte ranges of blocks we must not touch: <footer>…</footer> and the
    sections/articles whose id is in PROTECTED_IDS."""
    ranges = []
    for tag in ('footer',):
        for m in re.finditer(r'<%s\b' % tag, html, re.I):
            depth = 0; i = m.start(); end = len(html)
            for t in re.finditer(r'</?%s\b' % tag, html[m.start():], re.I):
                depth += 1 if not t.group(0).startswith('</') else -1
                if depth == 0:
                    end = m.start() + t.end(); break
            ranges.append((m.start(), end))
    for pid in PROTECTED_IDS:
        for m in re.finditer(r'<(\w+)[^>]*\bid="%s"' % re.escape(pid), html):
            tagname = m.group(1)
            depth = 0; end = len(html)
            for t in re.finditer(r'</?%s\b' % tagname, html[m.start():], re.I):
                depth += 1 if not t.group(0).startswith('</') else -1
                if depth == 0:
                    end = m.start() + t.end(); break
            ranges.append((m.start(), end))
    return ranges

def keep_scholar(text):
    if not SCHOLAR_QUOTES:
        return text
    for q in SCHOLAR_QUOTES:
        if q in text:
            return None
    return text

def strip_segment(seg, in_script):
    n = 0
    if in_script:
        def repl(m):
            nonlocal n
            lit = next(g for g in m.groups() if g is not None)
            new = MARK.sub('', lit)
            if new == lit:
                return m.group(0)
            n += len(MARK.findall(lit))
            return '"%s"' % new if m.group(1) is not None else ("'%s'" % new if m.group(2) is not None else '`%s`' % new)
        return JS_STR.sub(repl, seg), n
    # attributes
    def arepl(m):
        nonlocal n
        name = m.group(1).lower()
        if name in TEXT_ATTRS or re.fullmatch(r"data-[\w-]*note", name):
            val = m.group(3)
            if MARK.search(val):
                n += len(MARK.findall(val))
                return m.group(1) + m.group(2) + MARK.sub('', val) + m.group(4)
        return m.group(0)
    out = []
    pos = 0
    for t in TAG.finditer(seg):
        out.append(MARK.sub('', seg[pos:t.start()]))
        n += len(MARK.findall(seg[pos:t.start()]))
        out.append(ATTR.sub(arepl, t.group(0)))
        pos = t.end()
    tail = seg[pos:]
    n += len(MARK.findall(tail))
    out.append(MARK.sub('', tail))
    return ''.join(out), n

REGEX_CLASS = re.compile(r'/\[[^\]\n]*\]/[gimsuy]*')

def final_pass(html, prot):
    """Strip marks inside quoted literals anywhere outside protected ranges,
    keeping regex character classes (/[...]/) intact."""
    removed = 0
    # protect regex classes
    guards = {}
    def guard(m):
        k = '\u0000RX%d\u0000' % len(guards)
        guards[k] = m.group(0)
        return k
    tmp = REGEX_CLASS.sub(guard, html)
    pieces = []
    pos = 0
    for a, b in prot:
        pieces.append((tmp[pos:a], False)); pieces.append((tmp[a:b], True)); pos = b
    pieces.append((tmp[pos:], False))
    out = []
    for seg, keep in pieces:
        if keep:
            out.append(seg); continue
        def repl(m):
            nonlocal removed
            lit = next(g for g in m.groups() if g is not None)
            new = MARK.sub('', lit)
            if new == lit:
                return m.group(0)
            removed += len(MARK.findall(lit))
            return '"%s"' % new if m.group(1) is not None else ("'%s'" % new if m.group(2) is not None else '`%s`' % new)
        out.append(JS_STR.sub(repl, seg))
    res = ''.join(out)
    for k, v in guards.items():
        res = res.replace(k, v)
    return res, removed

def patch_page(path):
    html = open(path, encoding='utf-8').read()
    if not MARK.search(html):
        return 0, 0
    prot = protected_ranges(html)
    prot.sort()
    merged = []
    for a, b in prot:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    pieces = []
    pos = 0
    removed = 0
    for a, b in merged:
        if a > pos:
            pieces.append(('body', html[pos:a]))
        pieces.append(('keep', html[a:b]))
        pos = b
    if pos < len(html):
        pieces.append(('body', html[pos:]))
    out = []
    for kind, seg in pieces:
        if kind == 'keep':
            out.append(seg); continue
        # split out script/style so string literals can be treated separately
        pos2 = 0
        for m in re.finditer(r'<script\b[^>]*>(.*?)</script>|<style\b[^>]*>(.*?)</style>', seg, re.S | re.I):
            head = seg[pos2:m.start()]
            s, n = strip_segment(head, False); out.append(s); removed += n
            if m.group(1) is not None:
                out.append(seg[m.start():m.start(1)])
                s, n = strip_segment(m.group(1), True); out.append(s); removed += n
                out.append(seg[m.end(1):m.end()])
            else:
                out.append(seg[m.start():m.end()])
            pos2 = m.end()
        s, n = strip_segment(seg[pos2:], False); out.append(s); removed += n
    new = ''.join(out)
    new, extra = final_pass(new, merged)
    removed += extra
    if new != html:
        open(path, 'w', encoding='utf-8').write(new)
    return removed, len(MARK.findall(new))

if __name__ == '__main__':
    root = sys.argv[1]
    total = 0
    for page in sys.argv[2:]:
        p = os.path.join(root, page.lstrip('/'))
        p = p if p.endswith('.html') else os.path.join(p, 'index.html')
        r, left = patch_page(p)
        print('%-22s removed=%4d left=%4d' % (page, r, left))
        total += r
    print('total removed', total)
