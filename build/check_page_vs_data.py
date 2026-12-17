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
import glob, json, os, re, sys
from baseline_ladder import load, report

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LI = re.compile(r'<li id="(r\d+)">(.*?)</li>', re.S)
HREF = re.compile(r'href="([^"]+)"')
NUM = re.compile(r'^\s*\[\d+\]\s*')


def norm(t):
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'&[a-z]+;', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()



AR_DIGITS = '٠١٢٣٤٥٦٧٨٩'
PAGENUM = re.compile(r'\(ص\s*([0-9٠-٩]+)')


def _ascii(t):
    return ''.join(str(AR_DIGITS.index(c)) if c in AR_DIGITS else c for c in t)


def body_numbers(text):
    return [_ascii(m.group(1)) for m in PAGENUM.finditer(text)]


def page_sections(html):
    out = {}
    for m in re.finditer(r'<details class="acc pa-sec" id="([^"]+)"[^>]*>(.*?)</details>', html, re.S):
        body = re.sub(r'<summary.*?</summary>', ' ', m.group(2), flags=re.S)
        out[m.group(1)] = norm(body)
    for i, m in enumerate(re.finditer(r'<div class="kp-sec">(.*?)(?=<div class="kp-sec">|</section>|$)', html, re.S)):
        out['kp%d' % i] = norm(m.group(1))
    return out


def check_body_numbers(slug, html, d):
    """أرقام الصفحات في المتن: كل (صN) في الصفحة لازم تساوي (صN) في مكانها في الداتا.

    البنود بتحمي الإحالة، ودي بتحمي الرقم اللي القارئ بيقراه في السطر. الاتنين مشكلة واحدة:
    صفحة بتوعد برقم والصفحة اللي جنبها بتقول رقم تاني.
    """
    secs = d if isinstance(d, list) else d.get('sections') or []
    ps = page_sections(html)
    same = diff = unpaired = 0
    out = []
    for s in secs:
        if not isinstance(s, dict):
            continue
        sid = s.get('id')
        dt = []
        for p in s.get('paragraphs') or []:
            dt += body_numbers(p.get('text') or '')
        pt = body_numbers(ps.get(sid, '')) if sid in ps else []
        if not dt and not pt:
            continue
        if len(dt) != len(pt):
            unpaired += 1
            out.append((slug, sid, '(count)', '%d numbers' % len(pt), '%d numbers' % len(dt)))
            continue
        for a, b in zip(pt, dt):
            if a == b:
                same += 1
            else:
                diff += 1
                out.append((slug, sid, a, b, ''))
    return same, diff, unpaired, out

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
    bsame = bdiff = bunp = 0
    bfound = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'kings/*/index.html'))):
        slug = os.path.basename(os.path.dirname(path))
        data_path = os.path.join(ROOT, 'data/kings/%s.json' % slug)
        if not os.path.exists(data_path):
            continue
        d = json.load(open(data_path, encoding='utf-8'))
        same, diff, unpaired, out = check_body_numbers(slug, open(path, encoding='utf-8', errors='replace').read(), d)
        bsame += same
        bdiff += diff
        bunp += unpaired
        bfound += out
    print('in-body page numbers: %d match their data, %d differ, %d section(s) unpaired'
          % (bsame, bdiff, bunp))
    for slug, sid, a, b, note in bfound[:60]:
        print('  BODY %-24s %-5s page=%-6s data=%-6s %s' % (slug, sid, a, b, note))
    if len(bfound) > 60:
        print('  ... %d more' % (len(bfound) - 60))
    bad += bdiff + bunp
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
