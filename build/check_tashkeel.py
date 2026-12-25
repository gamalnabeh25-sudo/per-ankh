#!/usr/bin/env python3
"""Gate: page text must not carry Arabic tashkeel (Per Ankh content rule).

The rule (per-ankh-content.md, Narration): tashkeel belongs in the audio script,
not in page text. Quoted material is the one exception: text inside «...» or inside
a quote block keeps its marks exactly as the source has it.

Fails when visible page text carries U+064B-U+0652 (or U+0670) outside a quote:
  * text nodes
  * display attributes: title, alt, aria-label, placeholder, content, data-*-note
  * string literals inside <script>

Usage:  python3 build/check_tashkeel.py [root] [--strict]
Exit:   0 in warning mode (default), always - it only warns
        1 in --strict mode when violations remain
Warnings go to stderr so stdout stays parseable.
"""
import sys, os, re, json

MARKS = re.compile('[\u064B-\u0652\u0670]')
TEXT_ATTRS = {'title', 'alt', 'aria-label', 'placeholder', 'content'}
QUOTE_CLASS = re.compile(r'quote|blockquote|pull-?quote', re.I)
SCRIPT_BLOCK = re.compile(r'(<script\b[^>]*>)(.*?)(</script>)', re.S | re.I)
STYLE_BLOCK = re.compile(r'(<style\b[^>]*>)(.*?)(</style>)', re.S | re.I)
TAG = re.compile(r'<[^>]+>')
JS_STRING = re.compile(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`\\]|\\.)*)`')

def outside_quotes(text):
    """Yield (index, char) for marks that sit outside «...»."""
    q = False
    for i, ch in enumerate(text):
        if ch == '\u00ab':
            q = True
        elif ch == '\u00bb':
            q = False
        elif not q and MARKS.match(ch):
            yield i, ch

def snippet(text, i):
    return re.sub(r'\s+', ' ', text[max(0, i - 40):i + 40]).strip()

def check_page(path):
    html = open(path, encoding='utf-8').read()
    hits = []
    # 1. script blocks -> string literals only (code identifiers never carry marks)
    body = html
    for m in SCRIPT_BLOCK.finditer(html):
        for sm in JS_STRING.finditer(m.group(2)):
            lit = next(g for g in sm.groups() if g is not None)
            n = len(list(outside_quotes(lit)))
            if n:
                hits.append(('script', n, snippet(lit, next(iter(outside_quotes(lit)))[0])))
    body = SCRIPT_BLOCK.sub('', body)
    body = STYLE_BLOCK.sub('', body)
    # 2. tags -> display attributes
    for tag in TAG.finditer(body):
        raw = tag.group(0)
        for a in re.finditer(r'([\w:-]+)\s*=\s*"([^"]*)"', raw):
            name, val = a.group(1).lower(), a.group(2)
            if name in TEXT_ATTRS or re.fullmatch(r'data-[\w-]*-note', name):
                occ = list(outside_quotes(val))
                if occ:
                    hits.append(('attr:' + name, len(occ), snippet(val, occ[0][0])))
    # 3. text nodes, skipping quote blocks
    depth = 0
    pos = 0
    for tag in TAG.finditer(body):
        chunk = body[pos:tag.start()]
        if chunk:
            occ = list(outside_quotes(chunk))
            if occ and depth == 0:
                hits.append(('text', len(occ), snippet(chunk, occ[0][0])))
        t = tag.group(0)
        if re.match(r'<(blockquote|\w*quote\w*)\b', t, re.I):
            depth += 1
        elif re.match(r'</(blockquote|\w*quote\w*)\b', t, re.I):
            depth = max(0, depth - 1)
        pos = tag.end()
    tail = body[pos:]
    if tail:
        occ = list(outside_quotes(tail))
        if occ and depth == 0:
            hits.append(('text', len(occ), snippet(tail, occ[0][0])))
    return hits

# Known, accepted exceptions. Each entry names why it is allowed to keep its marks.
ALLOW = {
    'founder/community/footer blocks': 'owner-protected area, not ours to edit',
    'normalizeArabic regex class':     'code: the class lists the marks it strips from user input',
    'css-comment':                     'a CSS comment, never rendered',
    'library-dual-render':             'same string also renders at >=13.5px on /library/',
}

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    strict = '--strict' in sys.argv
    root = args[0] if args else '.'
    bad = []
    pages = 0
    for dp, dn, fn in os.walk(root):
        if '.git' in dp or 'node_modules' in dp:
            continue
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            p = os.path.join(dp, f)
            pages += 1
            h = check_page(p)
            if h:
                bad.append({'page': '/' + os.path.relpath(p, root).replace('index.html', ''),
                            'marks': sum(x[1] for x in h),
                            'where': sorted({x[0] for x in h}),
                            'sample': h[0][2][:160]})
    bad.sort(key=lambda r: -r['marks'])
    out = {'mode': 'strict' if strict else 'warning', 'pages': pages,
           'pages_with_marks': len(bad), 'total_marks': sum(r['marks'] for r in bad),
           'worst': bad[:20], 'known_exceptions': ALLOW}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if bad:
        sys.stderr.write('check_tashkeel: %d pages still carry tashkeel in page text '
                         '(%d marks). Mode=%s.\n'
                         % (len(bad), out['total_marks'], out['mode']))
    return (1 if bad else 0) if strict else 0

if __name__ == '__main__':
    sys.exit(main())
