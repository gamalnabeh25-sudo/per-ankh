#!/usr/bin/env python3
"""A page that denies what the data asserts, with the assertion missing from the page.

A wrong sentence on a live page is worse than any mechanical defect: 087-awsrkwn-althany said
«المصادر التي قرأناها لا تذكر نسبه صراحة، فلا نقول إنه ابنه» while Salim Hassan states the
descent on PDF 233 of volume 9, and the data file already carried the corrected sentence.
Nothing failed, because no gate compared a page's denial against the data's assertion.

What this looks for, in one section:
  * a sentence on the page that denies something (لا تذكر، لم نجد، لا نقول، لا نعتمد ...)
  * a sentence in the data that asserts the same thing and carries no denial
  * that assertion is NOT on the page at all

All three, not the denial alone: the «ما لا نعرفه» sections are full of honest denials
(«لم نجد في المصادر التي قرأناها ...») and a gate that counted those would be noise.

LIMITS, written here because a tool that states them is worth more than one that claims to
be complete:
  * Two sentences are treated as being about the same thing when they share at least three
    content words (words over three letters, minus a stop list). A case written in quite
    different words can pass unseen. So a clean run means «none found this way», not «none
    exists».
  * The page text is compared as rendered markup, so a section the page does not draw at all
    is skipped rather than reported: that is a build gap, not a claim.
  * It reads Arabic only.

Tested on 2026-12-21 in both directions: on 8859a731, before the page was fixed, it reports
one hit, 087-awsrkwn-althany/s1; on the tree after the fix it reports none. A gate that has
not been shown to fail on a known defect is not a gate.

  python3 build/check_page_data_claims.py                 # every king page
  python3 build/check_page_data_claims.py kings/087-awsrkwn-althany/index.html
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data/kings')

DENIAL = ('لا تذكر', 'لا يذكر', 'لا تسمي', 'لا يسمي', 'لم نجد', 'لا نجد', 'لا نقول',
          'لا نعتمد', 'لا نثبت', 'لا ننسب', 'لا يرد', 'لم يرد')

STOP = set('''المصادر التي قرأناها منها ذلك هذه الذي التى ولا لكن كما فيه فيها عليها إليه عليه
عن أن إن ما لا لم مع بعد قبل بين كل بعض غير حيث وهو وهي كان كانت يكون نحن نذكر نذكرها بعينها
مؤكدا اخرى آخر ايضا كذلك هذا هناك ثم أو أي وقد قد لها له بها به التي'''.split())

TAGS = re.compile('<[^>]+>')
NONWORD = re.compile('[^\u0621-\u064A0-9 ]')


def words(text):
    text = NONWORD.sub(' ', TAGS.sub(' ', text))
    return [w for w in text.split() if len(w) > 3 and w not in STOP]


def sentences(text):
    text = re.sub(r'\s+', ' ', TAGS.sub(' ', text))
    return [s.strip() for s in re.split(r'(?<=[.؟!])\s+', text) if len(s.strip()) > 25]


def page_sections(html):
    return {m.group(1): m.group(2) for m in
            re.finditer(r'<details[^>]*id="(s\d+|intro|tl|map|views|refs)"[^>]*>(.*?)</details>',
                        html, re.S)}


def sections_of(doc):
    for s in doc.get('sections') or []:
        parts = [(p if isinstance(p, str) else (p.get('text') or '')) for p in (s.get('paragraphs') or [])]
        yield s.get('id'), ' '.join(parts)


def check_page(path, slug):
    hits = []
    page = os.path.join(path, 'kings', slug, 'index.html')
    data = os.path.join(path, 'data', 'kings', slug + '.json')
    if not (os.path.exists(page) and os.path.exists(data)):
        return hits
    psec = page_sections(open(page, encoding='utf-8', errors='replace').read())
    doc = json.load(open(data, encoding='utf-8'))
    for sid, dtext in sections_of(doc):
        if sid == 'refs' or sid not in psec:
            continue
        dsents = sentences(dtext)
        psents = sentences(psec[sid])
        for sen in psents:
            if not any(k in sen for k in DENIAL):
                continue
            sw = set(words(sen))
            if len(sw) < 4:
                continue
            for dsen in dsents:
                if any(k in dsen for k in DENIAL):
                    continue
                if len(sw & set(words(dsen))) < 3:
                    continue
                dw = set(words(dsen))
                seen = max((len(dw & set(words(x))) / max(1, len(dw)) for x in psents), default=0)
                if seen >= 0.6:
                    continue          # the page carries the assertion too; that is a hedge, not a claim
                hits.append((slug, sid, sen, dsen))
                break
    return hits


def main(argv):
    if argv:
        slugs = sorted({p.rstrip('/').split('/')[-2] for p in argv})
        base = ROOT
    else:
        slugs = sorted(n[:-5] for n in os.listdir(DATA) if n.endswith('.json'))
        base = ROOT
    total = 0
    for slug in slugs:
        for slug_, sid, psen, dsen in check_page(base, slug):
            total += 1
            print('FAIL %s/%s' % (slug_, sid))
            print('  PAGE: %s' % psen)
            print('  DATA: %s' % dsen)
    print('page claims: %d page(s) checked | %d section(s) where the page denies what the data asserts'
          % (len(slugs), total))
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
