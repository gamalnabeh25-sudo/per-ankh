#!/usr/bin/env python3
"""Every word a script will speak has to be a word the page says.

A script that drifted from its page is not caught by comparing scripts with each other:
it reads perfectly and says something the site does not. This compares each script
sentence with the page's own visible text and reports the sentences the page does not
carry, so a batch can be checked before it is recorded instead of after.

The comparison is against the whole page, not one section: a section boundary is the
thing this script cannot reconstruct reliably on pages that repeat a heading, and the
question being asked is only whether the page says these words somewhere.

    python3 build/check_script_against_page.py --batch /downloads/batch-silent-02.json
    python3 build/check_script_against_page.py --batch FILE --min-coverage 0.9 --json
"""
import argparse
import difflib
import html as htmllib
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASH = re.compile(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
DROP = re.compile(r'<(script|style)\b.*?</\1>', re.S | re.I)


# Spoken text is allowed to say what the page writes in shorthand: a date the page prints
# as ٢٠٨١–١٩٣٨ ق.م is read out as «من ٢٠٨١ إلى ١٩٣٨ قبل الميلاد». Those expansions are not
# drift, so the page side is expanded before comparing, and digits are compared as digits.
EXPAND = ((re.compile(r'\bق\s*م\b'), 'قبل الميلاد'), (re.compile(r'&'), 'و'))


def norm(s):
    s = htmllib.unescape(s)
    s = unicodedata.normalize('NFKC', s)
    s = TASH.sub('', s)
    s = s.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789'))
    s = re.sub(r'[«»"\'\(\)\[\]،؛:!؟?.,،]', ' ', s)
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        s = s.replace(a, b)
    s = re.sub(r'\s+', ' ', s).strip()
    for pat, rep in EXPAND:
        s = pat.sub(rep, s)
    return s


def page_words(path):
    html = open(path, encoding='utf-8').read()
    html = DROP.sub(' ', html)
    html = re.sub(r'<[^>]+>', ' ', html)
    return norm(html).split()


def sentences(text):
    return [x.strip() for x in re.split(r'(?<=[.!؟])\s+', text) if x.strip()]


def coverage(sentence, page):
    """How much of this sentence the page carries, as a share of its words."""
    w = norm(sentence).split()
    if not w:
        return 1.0, []
    sm = difflib.SequenceMatcher(None, w, page, autojunk=False)
    matched = set()
    for a, b, size in sm.get_matching_blocks():
        matched.update(range(a, a + size))
    missing = [x for i, x in enumerate(w) if i not in matched]
    # a number the page prints in digits and the script says in words, or the other way
    # round, is the same fact; it is counted as carried so it cannot hide a real addition
    hard = [x for x in missing if not x.isdigit()]
    # a run of consecutive missing words is what an invented sentence looks like; a gap of
    # one or two words is how a page writes «1800-1850» where the script says «من ١٨٠٠ إلى ١٨٥٠»
    # joining words a page writes as a dash, a range or a year marker are not content
    FILLER = {'من', 'الي', 'قبل', 'الميلاد', 'في', 'عام', 'سنه', 'و', 'بين', 'الي', 'او'}
    run = best = 0
    for i, x in enumerate(w):
        if i in matched or x in FILLER:
            run = 0
        else:
            run += 1
            best = max(best, run)
    return len(matched) / len(w), hard, best


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--batch', required=True)
    ap.add_argument('--min-coverage', type=float, default=0.90)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    batch = json.load(open(a.batch, encoding='utf-8'))
    pages = {}
    for fam in sorted(os.listdir(ROOT)):
        d = os.path.join(ROOT, fam)
        if not os.path.isdir(d) or fam in ('build', 'data', 'assets', '.git'):
            continue
        for slug in sorted(os.listdir(d)):
            p = os.path.join(d, slug, 'index.html')
            if os.path.exists(p):
                pages[slug] = p
    out = []
    for s in batch['sections']:
        slug = s['page'].strip('/').split('/')[-1]
        if slug not in pages:
            out.append({'page': s['page'], 'section': s['section'], 'error': 'page not found'})
            continue
        page = page_words(pages[slug])
        low = []
        # a section that exists on the page but whose script says almost nothing is a
        # broken promise: the reader presses play and hears silence. Coverage alone
        # cannot catch it, because coverage measures what the script does say.
        if len(s['spoken_text'].strip()) < 40:
            low.append({'kind': 'FAIL', 'sentence': s['spoken_text'][:40],
                        'coverage': 0.0, 'longest_missing_run': 0,
                        'words_not_on_page': [], 'reason': 'script shorter than 40 chars'})
        for sent in sentences(s['spoken_text']):
            c, missing, run = coverage(sent, page)
            if c < a.min_coverage and missing:
                # a run of five content words the page does not carry is an invented
                # sentence; a low share alone is not, because a section of dates reads as
                # «من ١٨٠٠ إلى ١٨٥٠» while the page prints two numbers in a table cell
                kind = 'FAIL' if run >= 5 else 'WARN'
                low.append({'kind': kind, 'sentence': sent, 'coverage': round(c, 3),
                            'longest_missing_run': run, 'words_not_on_page': missing[:12]})
        out.append({'page': s['page'], 'section': s['section'], 'heading': s.get('heading', ''),
                    'sentences': len(sentences(s['spoken_text'])), 'flagged': low})
    bad = [x for x in out if any(f['kind'] == 'FAIL' for f in x.get('flagged', []))]
    warn = [x for x in out if x.get('flagged') and x not in bad]
    if a.json:
        print(json.dumps({'batch': a.batch, 'sections': out, 'sections_checked': len(out),
                          'sections_failed': len(bad), 'sections_warned': len(warn)}, ensure_ascii=False, indent=1))
    else:
        for x in out:
            if not x.get('flagged'):
                continue
            print('%-44s %-8s %s' % (x['page'], x['section'], x.get('heading', '')[:40]))
            for f in x['flagged'][:3]:
                print('   %s %.2f run=%d  %s' % (f['kind'], f['coverage'], f['longest_missing_run'],
                                                 ' '.join(f['words_not_on_page'])[:110]))
        print('%d section(s) checked, %d failed, %d warned' % (len(out), len(bad), len(warn)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
