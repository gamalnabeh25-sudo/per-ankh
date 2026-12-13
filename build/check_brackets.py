#!/usr/bin/env python3
"""Check that brackets balance in paragraph text and in narration.

Guillemets, parentheses and square brackets each have to open and close in
order. A closing mark with nothing open is a defect a reader notices before an
editor does, and it survives every other check: on 2026-12-13 a page carried
«...لمحاربة جلالتي».» with a quotation closed twice, and the word, reference,
schema and narration checks all passed it.

One exception, by ruling: «أ)» and «ب)» are ordinary Arabic list punctuation, so
a single letter followed by «)» is read as an enumerator and not as an unmatched
close. Anything else that does not balance fails the run.

  python3 build/check_brackets.py [--self-test] [paths...]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = (('(', ')'), ('«', '»'), ('[', ']'))
ARABIC_LETTER = re.compile(r'[ء-ي]')

def is_enumerator(t, i):
    """True when the «)» at i closes an «أ)» style list marker."""
    if i < 1 or t[i] != ')':
        return False
    if not ARABIC_LETTER.fullmatch(t[i - 1]):
        return False
    before = t[i - 2] if i >= 2 else ''
    return before == '' or before.isspace() or before in '.،؛:!؟»('

def scan(t, open_ch, close_ch):
    depth, bad = 0, []
    for i, ch in enumerate(t):
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            if close_ch == ')' and depth == 0 and is_enumerator(t, i):
                continue
            depth -= 1
            if depth < 0:
                bad.append(('extra close', i, t[max(0, i - 45):i + 6]))
                depth = 0
    if depth > 0:
        bad.append(('never closed', len(t), t[-55:]))
    return bad

def check_file(path):
    d = json.load(open(path, encoding='utf-8'))
    out = []
    for s in d.get('sections') or []:
        for i, p in enumerate(s.get('paragraphs') or []):
            t = p.get('text') or ''
            for o, c in PAIRS:
                for kind, pos, ctx in scan(t, o, c):
                    out.append((s.get('id'), 'p%d' % i, o + c, kind, ctx))
        t = s.get('narration') or ''
        for o, c in PAIRS:
            for kind, pos, ctx in scan(t, o, c):
                out.append((s.get('id'), 'narr', o + c, kind, ctx))
    return out

def self_test():
    import tempfile
    cases = [
        ('compliant text', 'يقول سليم حسن (ص18) إن «الاسم» قديم.', 0),
        ('enumeration', 'أ) مصادر قرأتُها: باقي المصادر (م1 إلى م24) في القسم 17. ب) أعمال لم أفتحها:', 0),
        # a defect in the source shows up twice: once in the paragraph and once
        # in the narration generated from it, which is what 060 did
        ('stray guillemet', 'عندما هبوا بثورة لمحاربة جلالتي».', 2),
        ('stray parenthesis', 'يقول سليم حسن ص18) إن الاسم قديم.', 2),
        ('nested citation', 'نشرها «سيجيلبرج» (Rec. Trav. XXI (1889) ص12-21)، ثم جاردنر.', 0),
    ]
    ok = True
    for name, text, want in cases:
        doc = {'slug': 't', 'sections': [{'id': 's1', 'narration': text, 'paragraphs': [{'text': text}]}]}
        f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(doc, f, ensure_ascii=False); f.close()
        got = len(check_file(f.name))
        os.unlink(f.name)
        print('%-4s %-22s findings %d (wanted %d)' % ('PASS' if got == want else 'FAIL', name, got, want))
        ok = ok and got == want
    return 0 if ok else 1

def main(argv):
    if '--self-test' in argv:
        return self_test()
    paths = [a for a in argv if not a.startswith('--')]
    if not paths:
        paths = sorted(p for p in glob.glob(os.path.join(ROOT, 'data/kings/*.json'))
                       if not p.endswith(('index.json', 'old-kingdom.json')) and '.images.' not in p)
    total = 0
    for p in paths:
        bad = check_file(p)
        if bad:
            total += len(bad)
            print('FAIL %s' % os.path.basename(p))
            for sid, where, pair, kind, ctx in bad:
                print('       section %-6s %-5s %-3s %-12s ...%s...' % (sid, where, pair, kind, ctx))
    print('\n%d files checked, %d unbalanced brackets' % (len(paths), total))
    return 1 if total else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
