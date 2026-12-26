#!/usr/bin/env python3
"""Every page number on the page has to be the number the data carries.

A page number that changed between the data and the HTML is not a typo: it sends a reader to
a different page of the edition the sentence cites. On 2026-12-17 two of three pages checked
had it — 022-mnkawra s1 said 180 in the JSON and 195 in the HTML, 061-amnhtb-althany said 293
and 308.

So this reads both layers and compares them per section as a multiset of numbers: the data's
paragraph text, and the page's rendered section.

A known section is covered by the pair it was written for, not by its name: the baseline
line carries `sig: page[508*1] data[514*1]`, and a section whose pair changed is CHANGED and
fails. A line without a sig: is UNSIGNED and fails, so the protection cannot rest on every
line happening to carry one. The signature holds each number's value and count, not order.

  python3 build/check_page_numbers.py
  python3 build/check_page_numbers.py --pages 022-mnkawra 061-amnhtb-althany

What this gate does NOT prove: a number that agrees with itself. On 2026-12-26 a wrong page
number survived every gate — validate_data, page_vs_data and check_source_names all exited 0 —
because the data and the page carried the same wrong number. A gate measures agreement, not
truth. Any new number has to be read off the image of the page, not from memory and not from
the previous version of the sentence:

  * a printed folio is read at 600 dpi zoomed on the number itself, not on the page image:
    at 250 dpi the Arabic-Indic 5 reads as 7 or 0 (leaf 170 of saleh.pdf reads «170» at 250
    dpi and is «155» at 600 dpi);
  * a claim that our copy is «مشوه» is a claim about the copy, so the page is opened before
    the sentence stands — the source may be blameless and simply have no number («؟؟؟»).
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


def signature(want, got):
    """The two numbers as they stand: the page's and the data's, with their counts."""
    def fmt(d):
        return ','.join('%s*%d' % (k, d[k]) for k in sorted(d))
    return 'page[%s] data[%s]' % (fmt(got), fmt(want))


SIG = re.compile(r'sig:\s*(page\[[^\]]*\]\s*data\[[^\]]*\])')


def load_baseline(path):
    """Keys «slug/section» that already differ, each with an owner, a date and a signature.

    A section whose numbers disagree is not a typo: it sends a reader to a different
    page of the edition the sentence cites. So the list is by name, and a line whose
    section no longer differs is reported as stale and fails the run.

    The name alone was not enough. A line covered «030/s5 differs», so the data number
    could be changed from 514 to 777 and the page's 508 stayed covered: the gate read a
    known section and said nothing. Each line now carries the pair it was written for —
    page[508*1] data[514*1] — and a line whose pair no longer matches is a changed
    section, not a known one.
    """
    out = {}
    if not path or not os.path.exists(path):
        return out
    for lineno, line in enumerate(open(path, encoding='utf-8'), 1):
        body = line.split('#', 1)[0].strip()
        if not body:
            continue
        key = body.split()[0]
        m = SIG.search(body)
        out[key] = (body, m.group(1) if m else None, lineno)
    return out


DECLARED = re.compile(r'^#\s*(\d+)\s+sections\b', re.M)


def declared_count(path):
    """The number the file states about itself, so the statement cannot drift from the list."""
    if not path or not os.path.exists(path):
        return None
    m = DECLARED.search(open(path, encoding='utf-8').read())
    return int(m.group(1)) if m else None


def main(argv):
    only = []
    if '--pages' in argv:
        only = argv[argv.index('--pages') + 1:]
    baseline = {}
    baseline_path = None
    if '--baseline' in argv:
        baseline_path = argv[argv.index('--baseline') + 1]
        baseline = load_baseline(baseline_path)
    bad = []
    sigs = []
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
                sigs.append(signature(want, got))
    keys = [b.split(':', 1)[0] for b in bad]
    known, changed = [], []
    for b, k, sig in zip(bad, keys, sigs):
        entry = baseline.get(k)
        if entry is None:
            continue
        if entry[1] is None:
            continue
        if entry[1] == sig:
            known.append(b)
        else:
            changed.append('%s: the line was written for %s, the tree now has %s'
                           % (k, entry[1], sig))
    unsigned = sorted((v[2], k) for k, v in baseline.items() if v[1] is None)
    stated = declared_count(baseline_path)
    header_wrong = None
    if stated is not None and stated != len(baseline):
        header_wrong = ('the file says %d sections, it holds %d lines'
                        % (stated, len(baseline)))
    fresh = [b for b, k in zip(bad, keys) if k not in baseline]
    stale = sorted(set(baseline) - set(keys))
    print('page numbers: %d page(s) compared | %d section(s) differ | %d known | %d changed '
          '| %d new%s%s'
          % (checked, len(bad), len(known), len(changed), len(fresh),
             (' | %d unsigned' % len(unsigned)) if unsigned else '',
             (' | %d stale' % len(stale)) if stale else ''))
    cap = 25
    if '--limit' in argv:
        cap = int(argv[argv.index('--limit') + 1])
    for c in (changed if cap == 0 else changed[:cap]):
        print('  CHANGED ' + c)
    shown = fresh if cap == 0 else fresh[:cap]
    for b in shown:
        print('  FAIL ' + b)
    if cap and len(fresh) > cap:
        print('  ... and %d more' % (len(fresh) - cap))
    for k in stale[:10]:
        print('  STALE %s no longer differs, remove the line' % k)
    for lineno, k in unsigned[:cap or None]:
        print('  UNSIGNED line %d: %s carries no sig:, so a line without its pair covers any '
              'number inside that section and counts as unknown, not known' % (lineno, k))
    if header_wrong:
        print('  HEADER %s: %s' % (baseline_path, header_wrong))
    return 1 if (fresh or stale or changed or unsigned or header_wrong) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
