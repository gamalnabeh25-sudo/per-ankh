#!/usr/bin/env python3
"""A second opinion glued inside one paragraph: a list to read, never a verdict.

Two things this gate refuses to mix, because treating them as one number is how the
count moved between 66 and 111:

  GLUED     a report verb and its speaker inside a paragraph: X says a thing, a comma,
            then a second speaker. The reader hears one sentence for two opinions.
  SPLIT     the second opinion opens its own paragraph, or starts a new sentence.
  NOT_FOUND the page does not use a template this gate can read, or the section is not
            there. An empty search is not evidence of absence: it is its own state and
            is never counted as SPLIT.

The rule, learned from sections read by eye:

  * a paragraph's first word is a split, never a glue (`003-gr s3`);
  * the bare verbs count, not only the waw forms (`060-thtms-althalth s4`);
  * a closing guillemet «» is a quote mark, not the end of a sentence;
  * «كما يذكر X» is a passing attribution, not a second opinion;
  * two opinions, each with its speaker named inside the sentence, separated by a
    comma, is the owner's style. Not a defect. Not ours to rewrite.

What the owner does call a defect (17 Dec): an opinion with no speaker, a speaker who
cannot be told apart, and two speakers whose words are tangled.

  python3 build/check_opinion_blocks.py             # report
  python3 build/check_opinion_blocks.py --selftest  # the cases read by eye, JSON and HTML
  python3 build/check_opinion_blocks.py --tsv PATH  # one row per finding, with the text before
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
VERB_RE = re.compile(r'(?<![^\s،؛])(?<!كما )(%s)\s+(%s)'
                     % ('|'.join(sorted(VERBS, key=len, reverse=True)),
                        '|'.join(map(re.escape, SPEAKERS))))
# نهاية جملة حقيقية. «» مش منها: علامة تنصيص حوالين اسم مش آخر جملة.
ENDERS = set('.؟!:)]…')

TEMPLATES = {
    'details': re.compile(r'<details class="acc pa-sec" id="([^"]+)"[^>]*>(.*?)</details>', re.S),
    'kp-card': re.compile(r'<div class="kp-sec">(.*?)(?=<div class="kp-sec">|</section>|$)', re.S),
}
NOISE = [re.compile(r'<summary.*?</summary>', re.S),
         re.compile(r'<div class="kp-hd">.*?</div>', re.S),
         re.compile(r'<button.*?</button>', re.S),
         re.compile(r'<span class="pa-badge[^"]*">.*?</span>', re.S),
         re.compile(r'<span class="kp-[nbt]"[^>]*>.*?</span>', re.S)]


def clean(html):
    for pat in NOISE:
        html = pat.sub(' ', html)
    return re.sub(r'<[^>]+>', ' ', html)


def glue_spans(text):
    """(offset, verb, speaker, text-before) for every opinion glued inside a paragraph."""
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
        out.append((m.start(), m.group(1), m.group(2), text[:m.start()][-70:]))
    return out


def page_sections(page):
    """{section-id or ordinal: [paragraph texts]} and the template name, or (None, None)."""
    for name, pat in TEMPLATES.items():
        blocks = pat.findall(page)
        if not blocks:
            continue
        out = {}
        for i, b in enumerate(blocks):
            key = b[0] if name == 'details' else i
            body = b[1] if name == 'details' else b
            paras = re.findall(r'<p[^>]*>(.*?)</p>', body, re.S)
            out[key] = [clean(p).strip() for p in paras]
        return out, name
    return None, None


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
        secs = d.get('sections', [])
        psecs, template = page_sections(page)
        for idx, s in enumerate(secs):
            hits = []
            for i, p in enumerate(s.get('paragraphs', [])):
                hits += [(i,) + h for h in glue_spans(p.get('text') or '')]
            if not hits:
                continue
            if psecs is None:
                state, page_hits = 'not_found', []
            else:
                key = s['id'] if template == 'details' else idx
                paras = psecs.get(key)
                if paras is None:
                    state, page_hits = 'not_found', []
                else:
                    page_hits = []
                    for i, p in enumerate(paras):
                        page_hits += [(i,) + h for h in glue_spans(p)]
                    state = 'glued' if page_hits else 'split'
            rows.append({'slug': d['slug'], 'section': s['id'], 'data': hits,
                         'page': page_hits, 'state': state, 'template': template})
    return rows


def report(rows):
    from collections import Counter
    c = Counter(r['state'] for r in rows)
    print('opinions glued inside one paragraph: %d section(s) on %d page(s)'
          % (len(rows), len({r['slug'] for r in rows})))
    print('  page glues them too: %d' % c.get('glued', 0))
    print('  page already splits them: %d' % c.get('split', 0))
    print('  page NOT READ (template not found or section missing): %d' % c.get('not_found', 0))
    if c.get('not_found'):
        print('  not read on: %s' % ', '.join(sorted({r['slug'] for r in rows if r['state'] == 'not_found'})))
    return c


def main(argv):
    if '--selftest' in argv:
        return selftest()
    rows = scan()
    report(rows)
    if '--tsv' in argv:
        path = argv[argv.index('--tsv') + 1]
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('slug\tsection\twhere\tstate\tpara_index\tchars_before\tverb\tspeaker\tbefore\n')
            for r in rows:
                for i, off, verb, who, before in r['data']:
                    fh.write('%s\t%s\tdata\t%s\t%d\t%d\t%s\t%s\t%s\n'
                             % (r['slug'], r['section'], r['state'], i, off, verb, who,
                                before.replace('\t', ' ')))
                for i, off, verb, who, before in r['page']:
                    fh.write('%s\t%s\tpage\t%s\t%d\t%d\t%s\t%s\t%s\n'
                             % (r['slug'], r['section'], r['state'], i, off, verb, who,
                                before.replace('\t', ' ')))
        print('written: %s' % path)
    return 0


def selftest():
    ok = True

    def check(label, cond, detail=''):
        nonlocal ok
        print('%s %s%s' % ('PASS' if cond else 'FAIL', label, ('' if cond else '  <- ' + detail)))
        ok = ok and cond

    # 1) JSON: a paragraph that opens with the verb is a split, not a glue.
    d = json.load(open(os.path.join(ROOT, 'data/kings/003-gr.json'), encoding='utf-8'))
    s = [x for x in d['sections'] if x['id'] == 's3'][0]
    hits = [h for p in s.get('paragraphs', []) for h in glue_spans(p.get('text') or '')]
    check('json 003-gr s3 (verb opens its paragraph) reads as split', not hits, repr(hits))

    # 2) JSON: the bare verb counts, and the comma glue is found once.
    d = json.load(open(os.path.join(ROOT, 'data/kings/060-thtms-althalth.json'), encoding='utf-8'))
    s = [x for x in d['sections'] if x['id'] == 's4'][0]
    hits = [h for p in s.get('paragraphs', []) for h in glue_spans(p.get('text') or '')]
    check('json 060-thtms-althalth s4 finds the glue before «دائرة المعارف البريطانية»',
          len(hits) == 1 and hits[0][2] == 'دائرة المعارف البريطانية', repr(hits))

    # 3) «» is not the end of a sentence: glued after a quote, split after a full stop.
    check('«» does not end a sentence',
          len(glue_spans('قال سليم حسن «نص» ويقول صالح إن كذا')) == 1)
    check('a full stop still splits',
          len(glue_spans('قال سليم حسن «نص». ويقول صالح إن كذا')) == 0)

    # 4) HTML: both page templates are read, and a page we cannot read says so.
    for slug, want in (('001-narmr', 'details'), ('147-taklwt-althalth', 'kp-card')):
        page = open(os.path.join(ROOT, 'kings', slug, 'index.html'), encoding='utf-8').read()
        secs, template = page_sections(page)
        check('html %s uses %s and is read' % (slug, want), template == want and bool(secs),
              'template=%r sections=%s' % (template, len(secs or {})))
    check('an unreadable page reports not_found, not split',
          page_sections('<html><body><p>لا شيء</p></body></html>') == (None, None))

    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
