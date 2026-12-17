#!/usr/bin/env python3
"""A second opinion glued inside one paragraph, by the only rule that survived reading.

Two things this gate refuses to mix, because treating them as one number is how the
count moved between 66 and 111:

  GLUED    a report verb and its speaker inside a paragraph: X says a thing, a comma,
           then a second speaker. The reader hears one sentence for two opinions.
  SPLIT    the second opinion opens its own paragraph, or starts a new sentence.
           That is the fix, not the defect.

The rule, learned from two sections read by eye:

  * a paragraph's first word is a split, never a glue (`003-gr s3`);
  * the bare verbs count, not only the waw forms (`060-thtms-althalth s4`);
  * a closing guillemet «» is a quote mark, not the end of a sentence.

  python3 build/check_opinion_blocks.py            # report over data/kings
  python3 build/check_opinion_blocks.py --selftest # the two read sections must pass
  python3 build/check_opinion_blocks.py --tsv PATH # one row per glued opinion

Exit 1 when --selftest fails. The report itself is not a gate: the count is a list to
read, not a verdict.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SPEAKERS = ['سليم حسن', 'عبد الحليم نور الدين', 'نور الدين', 'عبد العزيز صالح',
            'زاهي حواس', 'عبد الرحمن الرافعي', 'أحمد فخري', 'مارك لينر', 'تاليه',
            'أوكونور', 'بتري', 'صالح', 'حواس', 'فخري', 'لينر', 'شولمان', 'باينز',
            'ماكنمارا', 'إبسكو', 'يوركو', 'بريتانيكا', 'دائرة المعارف البريطانية']
SPEAKERS = sorted(set(SPEAKERS), key=len, reverse=True)

VERBS = ['يقول', 'يذكر', 'يرى', 'ينقل', 'تقول', 'تذكر',
         'ويقول', 'ويذكر', 'ويرى', 'وينقل', 'وتقول', 'وتذكر',
         'ويضيف', 'وتضيف', 'ويحكي', 'وينسب']
VERB_RE = re.compile(r'(?<![^\s،؛])(?<!كما )(%s)\s+(%s)' % ('|'.join(sorted(VERBS, key=len, reverse=True)),
                                                  '|'.join(map(re.escape, SPEAKERS))))
# نهاية جملة حقيقية. «» مش منها: علامة تنصيص حوالين اسم مش آخر جملة.
ENDERS = set('.؟!:)]…»')


def glue_spans(text):
    """(offset, verb, speaker) for every opinion glued inside this paragraph."""
    out = []
    for m in VERB_RE.finditer(text):
        head = text[:m.start()].rstrip(' \u00a0')
        if not head:
            continue                      # أول الباراجراف: فصل، مش لزق
        if head[-1] in '،؛':
            head = head[:-1].rstrip(' \u00a0')
            if not head:
                continue
        if head[-1] in ENDERS:
            continue                      # جملة جديدة: فصل
        out.append((m.start(), m.group(1), m.group(2)))
    return out


def page_paragraphs(page, sid):
    m = re.search(r'<details class="acc pa-sec" id="%s"[^>]*>' % re.escape(sid), page)
    if not m:
        return None
    nxt = page.find('<details', m.end())
    block = page[m.end(): nxt if nxt > 0 else len(page)]
    paras = re.findall(r'<p[^>]*>(.*?)</p>', block, re.S)
    return [re.sub(r'<[^>]+>', '', p) for p in paras]


def scan(root=ROOT):
    rows = []
    for f in sorted(glob.glob(os.path.join(root, 'data/kings/*.json'))):
        if f.endswith('.images.json'):
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict) or 'slug' not in d:
            continue
        page_path = os.path.join(root, 'kings', d['slug'], 'index.html')
        page = open(page_path, encoding='utf-8').read() if os.path.exists(page_path) else ''
        for s in d.get('sections', []):
            hits = []
            for i, p in enumerate(s.get('paragraphs', [])):
                t = p.get('text') or ''
                for off, verb, who in glue_spans(t):
                    hits.append((i, verb, who, off, t[:off][-70:]))
            if not hits:
                continue
            pp = page_paragraphs(page, s['id'])
            page_hits = []
            if pp is not None:
                for i, p in enumerate(pp):
                    for off, verb, who in glue_spans(p):
                        page_hits.append((i, verb, who, off, p[:off][-70:]))
            rows.append({'slug': d['slug'], 'section': s['id'], 'data': hits,
                         'page': page_hits, 'page_found': pp is not None})
    return rows


def main(argv):
    if '--selftest' in argv:
        return selftest()
    rows = scan()
    sections = len(rows)
    pages = len({r['slug'] for r in rows})
    both = [r for r in rows if r['page']]
    data_only = [r for r in rows if not r['page']]
    print('opinions glued inside one paragraph: %d section(s) on %d page(s)' % (sections, pages))
    print('  the page glues them too: %d section(s) on %d page(s)'
          % (len(both), len({r['slug'] for r in both})))
    print('  the page already splits them: %d section(s) on %d page(s)'
          % (len(data_only), len({r['slug'] for r in data_only})))
    if '--tsv' in argv:
        path = argv[argv.index('--tsv') + 1]
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('slug\tsection\twhere\tpara_index\tchars_before\tverb\tspeaker\tbefore\n')
            for r in rows:
                for i, verb, who, off, before in r['data']:
                    fh.write('%s\t%s\tdata\t%d\t%d\t%s\t%s\t%s\n'
                             % (r['slug'], r['section'], i, off, verb, who, before.replace('\t', ' ')))
                for i, verb, who, off, before in r['page']:
                    fh.write('%s\t%s\tpage\t%d\t%d\t%s\t%s\t%s\n'
                             % (r['slug'], r['section'], i, off, verb, who, before.replace('\t', ' ')))
        print('written: %s' % path)
    return 0


def selftest():
    """The two sections read by eye, kept here so the rule cannot drift back."""
    ok = True
    d = json.load(open(os.path.join(ROOT, 'data/kings/003-gr.json'), encoding='utf-8'))
    s = [x for x in d['sections'] if x['id'] == 's3'][0]
    hits = [h for p in s.get('paragraphs', []) for h in glue_spans(p.get('text') or '')]
    if hits:
        ok = False
        print('FAIL 003-gr s3: a paragraph that opens with «ويذكر أوكونور» was read as glued')
    d = json.load(open(os.path.join(ROOT, 'data/kings/060-thtms-althalth.json'), encoding='utf-8'))
    s = [x for x in d['sections'] if x['id'] == 's4'][0]
    hits = [h for p in s.get('paragraphs', []) for h in glue_spans(p.get('text') or '')]
    if len(hits) != 1 or hits[0][2] != 'دائرة المعارف البريطانية':
        ok = False
        print('FAIL 060-thtms-althalth s4: expected one glue before «دائرة المعارف البريطانية», got %r' % (hits,))
    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
