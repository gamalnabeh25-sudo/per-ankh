#!/usr/bin/env python3
"""check_glued_words.py - a word the reader cannot read, because two words became one.

The page can glue two words in the text itself: «وست ونفتيسالجيل الثالث» is not a
sentence, it is two sentences that lost the space between them. No tag analysis finds
this: the characters are simply adjacent. So the test is lexical.

Every page's visible text is read, a vocabulary is built from the whole tree, and a
token is reported when it is not part of the vocabulary and it splits cleanly into two
tokens that are - «ونفتيسالجيل» = «ونفتيس» + «الجيل». A token nobody else writes, that
is exactly two words everybody writes, is a glue until someone shows otherwise.

A case that is a real word and not a glue goes in known_glued_words.txt by name with a
written reason. The list is printed in full: this gate reports words, not a count.

  python3 build/check_glued_words.py            # the full list, exit 1 if any
  python3 build/check_glued_words.py --list     # same, with the page and the context
  python3 build/check_glued_words.py --selftest # prove both directions fire
"""
import argparse, glob, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KNOWN = os.path.join(HERE, 'known_glued_words.txt')

TAG = re.compile(r'<[^>]+>')
DROP = re.compile(r'<(script|style)\b.*?</\1>', re.S | re.I)
ARABIC = re.compile(r'[\u0621-\u064A]')
WORD = re.compile(r'[\u0621-\u064A]{2,}')

# a split needs both halves to be words somebody writes, and neither to be a
# one-letter particle riding on the other
MIN_HALF = 3
MIN_FREQ = 3


def pages():
    for p in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith(('node_modules', '.git', 'build')):
            continue
        yield rel, p


def text_of(html):
    s = DROP.sub(' ', html)
    s = TAG.sub(' ', s)
    return re.sub(r'\s+', ' ', s)


def build_vocab(texts):
    vocab = Counter()
    for t in texts.values():
        vocab.update(WORD.findall(t))
    return vocab


def splits(token, vocab):
    out = []
    for i in range(MIN_HALF, len(token) - MIN_HALF + 1):
        a, b = token[:i], token[i:]
        if vocab[a] >= MIN_FREQ and vocab[b] >= MIN_FREQ:
            out.append((a, b))
    return out


def load_known():
    known = set()
    if os.path.exists(KNOWN):
        for line in open(KNOWN, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                known.add(line.split('\t')[0])
    return known


def find():
    texts = {rel: text_of(open(p, encoding='utf-8', errors='replace').read())
             for rel, p in pages()}
    vocab = build_vocab(texts)
    hits = []
    for rel, t in texts.items():
        seen = set()
        for m in WORD.finditer(t):
            tok = m.group(0)
            if tok in vocab and vocab[tok] > 1:
                continue
            if tok in seen:
                continue
            parts = splits(tok, vocab)
            if not parts:
                continue
            seen.add(tok)
            ctx = t[max(0, m.start() - 45):m.end() + 45]
            hits.append((rel, tok, parts, ctx))
    return hits


def selftest():
    vocab = Counter({'ونفتيس': 9, 'الجيل': 40, 'طيبة': 30, 'يقيمون': 5})
    ok = []
    ok.append(('glued word splits', bool(splits('ونفتيسالجيل', vocab))))
    ok.append(('glued word 2 splits', bool(splits('طيبةيقيمون', vocab))))
    ok.append(('a real word does not split', not splits('المعبودات', vocab)))
    for label, passed in ok:
        print(('PASS ' if passed else 'FAIL ') + label)
    return 0 if all(p for _, p in ok) else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        rc = selftest()
        print('selftest:', 'PASS' if rc == 0 else 'FAIL')
        return rc

    known = load_known()
    hits = find()
    unowned = [h for h in hits if h[1] not in known]
    print('glued words found: %d · known by name: %d · to fix: %d'
          % (len(hits), len(hits) - len(unowned), len(unowned)))
    for rel, tok, parts, ctx in unowned:
        print('  %-40s %-28s = %s' % (rel, tok, ' + '.join(parts[0])))
        if args.list:
            print('        ...%s...' % ctx)
    return 0 if not unowned else 1


if __name__ == '__main__':
    sys.exit(main())
