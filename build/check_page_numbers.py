#!/usr/bin/env python3
"""Every page number on the page has to be the number the data carries.

A page number that changed between the data and the HTML is not a typo: it sends a reader to
a different page of the edition the sentence cites. On 2026-12-17 two of three pages checked
had it — 022-mnkawra s1 said 180 in the JSON and 195 in the HTML, 061-amnhtb-althany said 293
and 308.

So this reads both layers and compares them per section as a multiset of numbers: the data's
paragraph text, and the page's rendered section.

  python3 build/check_page_numbers.py
  python3 build/check_page_numbers.py --pages 022-mnkawra 061-amnhtb-althany
"""
import json
import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data/kings')
PAGE = re.compile('ص\\s*\\.?\\s*(\\d{1,4})')
ISOLATE = re.compile('ص\s*(?:<span[^>]*>)?\s*(\d{1,4})')


TAGS = re.compile('<[^>]+>')


def numbers(text, from_html=False):
    if from_html:
        text = TAGS.sub(' ', text)
    return Counter(int(m) for m in PAGE.findall(text))


def section_texts(html):
    out = {}
    for m in re.finditer('<details[^>]*id="(s\\d+|intro|tl|map|views|refs)"[^>]*>(.*?)</details>', html, re.S):
        out[m.group(1)] = m.group(2)
    return out


def data_sections(doc):
    out = {}
    for s in doc.get('sections') or []:
        parts = []
        for p in s.get('paragraphs') or []:
            parts.append(p if isinstance(p, str) else (p.get('text') or ''))
        out[s.get('id')] = ' '.join(parts)
    return out


def load_baseline(path):
    """Keys «slug/section» that already differ, each with an owner and a date.

    A section whose numbers disagree is not a typo: it sends a reader to a different
    page of the edition the sentence cites. So the list is by name, not a ceiling, and
    a line whose section no longer differs is reported as stale and fails the run.
    """
    out = {}
    if not path or not os.path.exists(path):
        return out
    for line in open(path, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        key = line.split()[0]
        out[key] = line
    return out


def main(argv):
    only = []
    if '--pages' in argv:
        only = argv[argv.index('--pages') + 1:]
    baseline = {}
    if '--baseline' in argv:
        baseline = load_baseline(argv[argv.index('--baseline') + 1])
    bad = []
    checked = 0
    for name in sorted(os.listdir(DATA)):
        if not name.endswith('.json'):
            continue
        slug = name[:-5]
        if only and slug not in only:
            continue
        page = os.path.join(ROOT, 'kings', slug, 'index.html')
        if not os.path.exists(page):
            continue
        doc = json.load(open(os.path.join(DATA, name), encoding='utf-8'))
        dsec = data_sections(doc)
        psec = section_texts(open(page, encoding='utf-8', errors='replace').read())
        checked += 1
        for sid, dtext in dsec.items():
            if sid not in psec or sid == 'refs':
                continue
            want, got = numbers(dtext), numbers(psec[sid], from_html=True)
            if want != got:
                bad.append('%s/%s: data %s | page %s | only page: %s | only data: %s'
                           % (slug, sid, dict(want), dict(got), dict(got - want), dict(want - got)))
    keys = [b.split(':', 1)[0] for b in bad]
    known = [b for b, k in zip(bad, keys) if k in baseline]
    fresh = [b for b, k in zip(bad, keys) if k not in baseline]
    stale = sorted(set(baseline) - set(keys))
    print('page numbers: %d page(s) compared | %d section(s) differ | %d known | %d new%s'
          % (checked, len(bad), len(known), len(fresh),
             (' | %d stale' % len(stale)) if stale else ''))
    cap = 25
    if '--limit' in argv:
        cap = int(argv[argv.index('--limit') + 1])
    shown = fresh if cap == 0 else fresh[:cap]
    for b in shown:
        print('  FAIL ' + b)
    if cap and len(fresh) > cap:
        print('  ... and %d more' % (len(fresh) - cap))
    for k in stale[:10]:
        print('  STALE %s no longer differs, remove the line' % k)
    return 1 if (fresh or stale) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
