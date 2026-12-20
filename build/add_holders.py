#!/usr/bin/env python3
"""Put the name of the person whose opinion it is into the data, once.

The views section of a king page lists opinions. On the page each opinion sits in a
card whose header carries the name:

  <div class="vw"><div class="vh"><b>سليم حسن</b><span class="vr">عالم آثار مصري</span></div>
    <p>رأيه: يذكر أن المؤرخين اختلفوا …</p></div>

The paragraph is a descendant of the card, so the name is found by containment, not
by position in a list. The data file has the same paragraphs, one per card, and no
name: the spoken layer stripped «رأيه:» and the sentence went out nameless («يذكر أن
المؤرخين اختلفوا»), which is a report with no reporter.

This writes `holder` onto the data paragraph, and only when the card paragraph and
the data paragraph open with the same five words. A paragraph whose holder cannot be
proved is left alone and reported; it stays on the page and comes out of the audio.

  python3 build/add_holders.py --check     # say what would change, with the evidence
  python3 build/add_holders.py --apply     # write it
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'<div class="vw">(.*?)(?=<div class="vw">|</div>\s*</div>)', re.S)
NAME = re.compile(r'<div class="vh">\s*<b>(.*?)</b>', re.S)
PAR = re.compile(r'<p>(.*?)</p>', re.S)
OPINION = re.compile(r'^(?:رأيه|رأيها|رأيهما)\s*:\s*')


def text(html):
    t = re.sub(r'<[^>]+>', ' ', html)
    t = re.sub(r'&[a-z]+;', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def words(t, n=5):
    return text(t).split()[:n]


def cards_of(slug):
    path = os.path.join(ROOT, 'kings', slug, 'index.html')
    if not os.path.exists(path):
        return []
    html = open(path, encoding='utf-8').read()
    out = []
    for card in CARD.findall(html):
        m = NAME.search(card)
        if not m:
            continue
        name = text(m.group(1))
        body = [text(p) for p in PAR.findall(card)]
        body = [OPINION.sub('', b) for b in body if b and not b.startswith('المصدر')]
        if name and body:
            out.append((name, body[0]))
    return out


def main(argv):
    apply_ = '--apply' in argv
    total_named = total_skipped = total_have = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'data/kings/*.json'))):
        if path.endswith(('index.json', 'old-kingdom.json')) or '.images.' in path:
            continue
        slug = os.path.basename(path)[:-5]
        cards = cards_of(slug)
        if not cards:
            continue
        raw_before = open(path, encoding='utf-8').read()
        d = json.load(open(path, encoding='utf-8'))
        # شكل الملف بيتقاس بالبايت: المسافة البادئة *و* سطر أخير ولا لأ.
        # من غير السطر الأخير في المقارنة، ملف زي 001-narmr (indent=2 + سطر أخير)
        # ما بيتطابقش، فيرجع لـindent=1 ويكتب الملف كله من جديد — نفس العيب بشكل تاني.
        tail = '\n' if raw_before.endswith('\n') else ''
        indent_of = next((i for i in (1, 2, 4)
                          if json.dumps(d, ensure_ascii=False, indent=i) + tail == raw_before), 1)
        changed = 0
        for s in d.get('sections') or []:
            for q in s.get('paragraphs') or []:
                raw = q.get('text') or ''
                if not OPINION.match(raw.strip()):
                    continue
                if q.get('holder'):
                    total_have += 1        # مكتوب بالفعل: --check يعدّ اللي فاضل، مش اللي اتعمل
                    continue
                w = words(OPINION.sub('', raw.strip()))
                hits = [name for name, body in cards if words(body) == w]
                if len(hits) == 1:
                    q['holder'] = hits[0]
                    total_named += 1
                    changed += 1
                    if changed <= 3:
                        print('  %-12s %-24s %s' % (slug, hits[0], ' '.join(w)))
                else:
                    total_skipped += 1
                    print('  SKIP %-12s %d match(es) for: %s' % (slug, len(hits), ' '.join(w)))
        if apply_ and changed:
            open(path, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=indent_of) + tail)
    print('%d paragraph(s) get a holder, %d already named, %d left without one'
          % (total_named, total_have, total_skipped))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
