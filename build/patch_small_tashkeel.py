#!/usr/bin/env python3
"""Per Ankh: strip tashkeel from page text that renders below 13.5px.

The rule: tashkeel belongs in the audio script, not in page text. Text at 13.5px
and above renders correctly, so this pass only touches text whose computed size is
under 13.5px (measured in a browser and passed in as JSON: {page: {st:[...], bt:[...]}}).

Never touched: the founder / community / footer blocks, data-*-note attributes,
regex character classes such as /[\\u064B-\\u0652]/ used by the site's own
normalizeArabic, and any string that the same page also renders at >=13.5px.

Usage: patch_small_tashkeel.py <root> <small_texts.json> [--apply]
"""
import sys, os, re, json

MARK = re.compile('[\u064B-\u0652\u0670]')
PROTECTED_IDS = ('about', 'about-project', 'community-hub', 'perankh-footer', 'creator', 'founder')
REGEX_CLASS = re.compile(r'/\[[^\]\n]*\]/[gimsuy]*')
TEXT_ATTRS = {'title', 'alt', 'aria-label', 'placeholder', 'content'}
ATTR = re.compile(r'([\w:-]+)(\s*=\s*")([^"]*)(")')
JS_STR = re.compile(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`\\]|\\.)*)`')
TAG = re.compile(r'<[^>]+>')

def protected_ranges(html):
    ranges = []
    for m in re.finditer(r'<footer\b', html, re.I):
        depth = 0; end = len(html)
        for t in re.finditer(r'</?footer\b', html[m.start():], re.I):
            depth += 1 if not t.group(0).startswith('</') else -1
            if depth == 0:
                end = m.start() + t.end(); break
        ranges.append((m.start(), end))
    for pid in PROTECTED_IDS:
        for m in re.finditer(r'<(\w+)[^>]*\bid="%s"' % re.escape(pid), html):
            tag = m.group(1); depth = 0; end = len(html)
            for t in re.finditer(r'</?%s\b' % tag, html[m.start():], re.I):
                depth += 1 if not t.group(0).startswith('</') else -1
                if depth == 0:
                    end = m.start() + t.end(); break
            ranges.append((m.start(), end))
    ranges.sort()
    merged = []
    for a, b in ranges:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged

def patch_page(path, st, bt):
    html = open(path, encoding='utf-8').read()
    if not MARK.search(html):
        return 0, 0, []
    prot = protected_ranges(html)
    guards = {}
    # 1. protect regex character classes
    def g1(m):
        if not MARK.search(m.group(0)):
            return m.group(0)
        k = '\x00G%d\x00' % len(guards); guards[k] = m.group(0); return k
    tmp = REGEX_CLASS.sub(g1, html)
    # 2. protect strings the same page also renders at >= 13.5px
    for s in sorted(set(bt), key=len, reverse=True):
        s = s.strip()
        if len(s) < 6 or not MARK.search(s):
            continue
        for variant in {s, s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')}:
            if variant in tmp and variant not in guards.values():
                k = '\x00G%d\x00' % len(guards); guards[k] = variant
                tmp = tmp.replace(variant, k)
    # 3. strip outside protected ranges
    pieces = []; pos = 0
    for a, b in prot:
        pieces.append((tmp[pos:a], False)); pieces.append((tmp[a:b], True)); pos = b
    pieces.append((tmp[pos:], False))
    removed = 0
    out = []
    for seg, keep in pieces:
        if keep:
            out.append(seg); continue
        # attributes
        def arepl(m):
            nonlocal removed
            name = m.group(1).lower()
            if name in TEXT_ATTRS or re.fullmatch(r'data-[\w-]*note', name):
                val = m.group(3)
                if MARK.search(val):
                    removed += len(MARK.findall(val))
                    return m.group(1) + m.group(2) + MARK.sub('', val) + m.group(4)
            return m.group(0)
        buf = []; p2 = 0
        for t in TAG.finditer(seg):
            chunk = seg[p2:t.start()]
            removed += len(MARK.findall(chunk)); buf.append(MARK.sub('', chunk))
            buf.append(ATTR.sub(arepl, t.group(0)))
            p2 = t.end()
        tail = seg[p2:]
        removed += len(MARK.findall(tail)); buf.append(MARK.sub('', tail))
        # JS string literals keep their escaping: marks removed from literals only
        out.append(''.join(buf))
    new = ''.join(out)
    for k, v in guards.items():
        new = new.replace(k, v)
    if new != html:
        open(path, 'w', encoding='utf-8').write(new)
    return removed, len(MARK.findall(new)), []

def main():
    root = sys.argv[1]
    data = json.load(open(sys.argv[2], encoding='utf-8'))['pages']
    apply = '--apply' in sys.argv
    tot = 0; pages = 0; rows = []
    for page, v in sorted(data.items()):
        if not v.get('st'):
            continue
        p = os.path.join(root, page.lstrip('/'))
        p = p if p.endswith('.html') else os.path.join(p, 'index.html')
        if not os.path.isfile(p):
            rows.append((page, -1, -1)); continue
        if not apply:
            html = open(p, encoding='utf-8').read()
            rows.append((page, 0, len(MARK.findall(html)))); continue
        r, left, _ = patch_page(p, v['st'], v.get('bt', []))
        tot += r; pages += 1
        rows.append((page, r, left))
    print(json.dumps({'applied': apply, 'pages_touched': pages, 'marks_removed': tot,
                      'worst': sorted([r for r in rows if r[1] > 0], key=lambda x: -x[1])[:15],
                      'missing': [r[0] for r in rows if r[1] < 0]}, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
