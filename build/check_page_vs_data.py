#!/usr/bin/env python3
"""Refuse a page whose text carries more than the data that is supposed to generate it.

The king pages are rendered from data/kings/<slug>.json, but the page has been edited
by hand in places the renderer does not know about. 030-wnys is the case that was
found: the page's reference [1] reads «ج1 (طبعة هنداوي 2019)، الفصل 15» and links to
hindawi, while the data says «ج1، الفصل 15» and links to archive.org. Re-rendering
would quietly replace the richer page with the poorer data.

The same shape as render_king.py replacing the responsive <picture><source> banners
with a plain <img>: the tool assumes the data is the higher source, and in places the
page is.

So: for every reference, the page's citation and link must match the data. A
difference is reported with both sides, and the run fails.

  python3 build/check_page_vs_data.py
"""
import glob, html, json, os, re, sys
from baseline_ladder import load, report

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LI = re.compile(r'<li id="(r\d+)">(.*?)</li>', re.S)
HREF = re.compile(r'href="([^"]+)"')
NUM = re.compile(r'^\s*\[\d+\]\s*')


def norm(t):
    # A gate that fails on punctuation is a gate nobody reads. The first version of
    # this function left &#x27; undecoded (its entity rule only matched &name;), kept
    # «ص 215» apart from «ص215», and treated «2022 :» and «2022:» as different
    # citations. Punctuation and spacing are not content; digits and words are, and
    # the two proofs below keep them strict: 217 -> 218 fails, الفصل 15 -> 16 fails.
    t = html.unescape(t)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s*([،:.؛\-–—])\s*', r'\1', t)
    t = re.sub(r'(?<=[صج])\s+(?=[\d٠-٩])', '', t)
    t = re.sub(r'\s+و\s*', ' و', t)
    return re.sub(r'\s+', ' ', t).strip(' :—-.')


def main(argv):
    bad = ok = 0
    found = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'kings/*/index.html'))):
        slug = os.path.basename(os.path.dirname(path))
        data_path = os.path.join(ROOT, 'data/kings/%s.json' % slug)
        if not os.path.exists(data_path):
            continue
        d = json.load(open(data_path, encoding='utf-8'))
        refs = {str(r.get('id')): r for r in d.get('references') or []}
        if not refs:
            continue
        html = open(path, encoding='utf-8', errors='replace').read()
        for anchor, body in LI.findall(html):
            rid = anchor[1:]
            if rid not in refs:
                continue
            # The anchor's own text is the link label the page shows; it is not part
            # of the citation, and leaving it in made 233 references look wrong.
            page_cite = norm(re.sub(r'<a\b.*?</a>', ' ', body, flags=re.S))
            page_cite = norm(NUM.sub('', page_cite)).strip()
            m = HREF.search(body)
            page_url = m.group(1) if m else ''
            data_cite = norm(refs[rid].get('citation') or '')
            data_url = (refs[rid].get('url') or '').strip()
            same_cite = page_cite.startswith(data_cite) and len(page_cite) == len(data_cite)
            same_url = (page_url or '') == data_url
            if same_cite and same_url:
                ok += 1
                continue
            bad += 1
            found.append((slug, rid))
            print('FAIL %-24s [%s]' % (slug, rid))
            if not same_cite:
                print('     page: %s' % page_cite[:110])
                print('     data: %s' % data_cite[:110])
            if not same_url:
                print('     page link: %s' % (page_url or '(none)'))
                print('     data link: %s' % (data_url or '(none)'))
    print('%d reference(s) match their data, %d do not' % (ok, bad))
    baseline = None
    for a in argv:
        if a.startswith('--baseline='):
            baseline = a.split('=', 1)[1]
    if '--baseline' in argv:
        i = argv.index('--baseline')
        baseline = argv[i + 1] if i + 1 < len(argv) else None
    if baseline:
        known, expired = load(baseline, '--strict-baseline' in argv)
        return report(known, [0] * len(known), found, expired, 'page_vs_data',
                      '--strict-baseline' in argv, '%s | %s')
    # Not in publish.sh yet, on purpose: 134 references diverge today and the data has
    # to catch up with the pages before this can stop a push. Run it by hand before any
    # re-render, which is the case it exists for.
    return 0 if '--warn' in argv else (1 if bad else 0)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
