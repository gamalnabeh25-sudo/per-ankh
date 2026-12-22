#!/usr/bin/env python3
"""Repeated text inside one page: a word said twice in a row, or a sentence said twice.

Read-only. It prints one line per finding and never edits a page.

    python3 build/check_duplicate_text.py                # every page
    python3 build/check_duplicate_text.py kings/014-zwsr # one page or a directory

Two rules that took a wrong count to learn:

  * Paragraph boundaries are respected. Text is taken per <p> block, never by gluing a
    heading to the next word: that glue invented 46 of 54 findings on 20 Dec 2026.
  * Arabic distributive doubling is not a repeat. «موضعاً موضعاً» is one phrase, so a
    doubled word carrying tanween (ًٌٍ) is skipped.

Sentences are compared only when both are 60 characters or longer after normalising
diacritics, tatweel and punctuation, so a short rhetorical echo is not a finding.

What fails and what is only printed:

  * A repeated sentence fails the gate. Same sentence, same page, 60+ characters.
  * A doubled word is PRINTED ONLY. Arabic doubles a word for meaning («واحدة واحدة»,
    «موضعاً موضعاً») and a royal Horus name can carry the same word twice («حر حر ماعت»),
    so a doubled word is a line to read, not a defect. Counting it as one is how the
    DUP-WORD check reported 46 invented findings out of 54 on 20 Dec 2026.
  * Interface instructions («اضغط على…») are skipped: the same line under two pictures
    is a label, not repeated prose.
"""
import glob
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIACRITICS = '\u064b-\u0652\u0670\u0640'

def paragraphs(path):
    t = open(path, encoding='utf-8').read()
    body = re.sub(r'<script.*?</script>', ' ', t, flags=re.S)
    body = re.sub(r'<style.*?</style>', ' ', body, flags=re.S)
    blocks = re.findall(r'<p\b[^>]*>(.*?)</p>', body, re.S)
    if not blocks:
        blocks = [body]
    out = []
    for b in blocks:
        txt = re.sub(r'<[^>]+>', ' ', b)
        txt = unicodedata.normalize('NFKC', txt)
        txt = re.sub(r'\s+', ' ', txt).strip()
        if txt:
            out.append(txt)
    return out

def norm(s):
    s = unicodedata.normalize('NFKC', s)
    s = re.sub('[%s]' % DIACRITICS, '', s)
    s = re.sub(r'[«»"\'،؛:.!؟()\[\]—–-]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def doubled_words(par):
    found = []
    toks = par.split(' ')
    for i in range(len(toks) - 1):
        a, b = toks[i].strip('«»"\'()،؛:.!؟'), toks[i + 1].strip('«»"\'()،؛:.!؟')
        if not a or a != b:
            continue
        # distributive doubling carries tanween on the first word
        if re.search('[%s]' % DIACRITICS, toks[i]):
            continue
        found.append(a)
    return found

def is_reference_line(par):
    """A bibliography entry repeated in two reference lists is not repeated prose."""
    if 'http' in par or 'archive.org' in par or 'hindawi.org' in par:
        return True
    # a source line under a picture or an entry names its source once per entry
    if par.startswith('المصدر') or par.startswith('مصدر:') or par.startswith('المصادر'):
        return True
    # an audit line restates a claim and names where it sits: «في «نبذة سريعة» (رأي): …»
    if re.match(r'^في «[^»]{1,40}» \(', par):
        return True
    if re.search(r'\b(18|19|20)\d{2}\b', par) and len(par) < 260:
        return True
    return False


def sentences(par):
    parts = re.split(r'(?<=[.!؟])\s+', par)
    return [p for p in parts if len(norm(p)) >= 60]

def main(argv):
    args = [a for a in argv[1:] if not a.startswith('-')]
    targets = []
    if args:
        for a in args:
            p = os.path.join(ROOT, a)
            if os.path.isdir(p):
                targets += sorted(glob.glob(os.path.join(p, '**', 'index.html'), recursive=True))
            else:
                targets.append(p)
    else:
        targets = sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True))

    pages = dup_words = dup_sents = 0
    for path in targets:
        if not os.path.exists(path):
            continue
        rel = os.path.relpath(path, ROOT)
        pages += 1
        seen = {}
        for i, par in enumerate(paragraphs(path), 1):
            for w in doubled_words(par):
                dup_words += 1
                print('%s\tp%d\tword\t%s' % (rel, i, w))
            if is_reference_line(par):
                continue
            for s in sentences(par):
                if s.startswith('اضغط'):
                    continue
                k = norm(s)
                if k in seen:
                    dup_sents += 1
                    print('%s\tp%d\tduplicate_sentence\t%s' % (rel, i, s[:70]))
                else:
                    seen[k] = i
    print('duplicate text: %d page(s) checked | %d doubled word(s) printed, not counted | %d repeated sentence(s)'
          % (pages, dup_words, dup_sents))
    return 1 if dup_sents else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
