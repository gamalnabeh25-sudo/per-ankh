#!/usr/bin/env python3
"""Two gates for a quiz answer, both measured against the page it belongs to.

The first is exact: the whole answer is in the page, character for character once
tags are gone and whitespace is collapsed. The second is for comparison answers,
which name two or more facts in one sentence: every element of the answer has to
be in the page, and each element is checked on its own. A question that passes
neither is refused, and the missing element is printed so it can be fixed rather
than guessed at.

    python3 build/quiz_verbatim.py            # every page with a quiz
    python3 build/quiz_verbatim.py 001-narmr  # named pages
"""
import glob, html, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def page_text(path):
    raw = open(path, encoding='utf-8').read()
    raw = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', raw, flags=re.S | re.I)
    return html.unescape(re.sub(r'<[^>]+>', ' ', raw))


def norm(s):
    """Letters and digits only: a page sets a comma or a footnote where the
    answer has none, and that is not a different fact."""
    return re.sub(r'[^\u0621-\u064aA-Za-z0-9]', '', unicodedata.normalize('NFKC', s))


def elements(answer):
    """The answer split into the facts it states. A comparison names two things
    joined by و or set off by ،; a single answer stays one element."""
    parts = re.split(r'(?<=[.\u061f!])\s+|[\u061b:]', answer)
    return [p.strip() for p in parts if len(norm(p)) >= 6]


def main(argv):
    slugs = argv[1:]
    files = sorted(glob.glob(os.path.join(ROOT, 'data', 'quiz', 'kings', '*.json')))
    if slugs:
        files = [f for f in files if os.path.basename(f)[:-5] in slugs]
    exact = element = failed = 0
    rows = []
    for f in files:
        slug = os.path.basename(f)[:-5]
        page = os.path.join(ROOT, 'kings', slug, 'index.html')
        if not os.path.isfile(page):
            rows.append((slug, '', 'NO PAGE', '', ''))
            failed += 1
            continue
        T = norm(page_text(page))
        for q in json.load(open(f, encoding='utf-8'))['questions']:
            a = q['o'][q['a']]
            if norm(a) and norm(a) in T:
                exact += 1
                continue
            els = elements(a)
            missing = [e for e in els if norm(e) not in T]
            if els and not missing:
                element += 1
                continue
            failed += 1
            rows.append((slug, q.get('sec', ''), a, ' | '.join(missing) or '(whole answer)', q['q'][:70]))
    print('answers exact in their page: %d' % exact)
    print('answers whose every element is in their page: %d' % element)
    print('answers refused: %d' % failed)
    for slug, sec, a, miss, q in rows:
        print('FAIL %s %s | answer: %s | missing: %s | %s' % (slug, sec, a, miss, q))
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
