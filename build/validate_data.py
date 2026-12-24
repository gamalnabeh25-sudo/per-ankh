#!/usr/bin/env python3
"""Validate king content data files against the contract.

  python3 build/validate_data.py [slug ...]

Exit code 1 if any file has an error. Warnings do not fail the run.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BADGES = {'موثّق', 'محل خلاف', 'لم يُتحقق منه'}
NOISE = ('استمع لهذا القسم', 'صوت اصطناعي')

# The keys each node may carry. A citation can only hang off a declared key, so
# these lists are what makes "every place a reference can be attached" a finite,
# checkable set instead of whatever the last file happened to use.
# 'narration' is deliberately absent at file level. Only a section's narration is
# read (render_king.py ignores the file-level field; gen_spoken.py and the checks
# read s['narration']). A file-level copy sat beside the section text and drifted
# from it -- 045 carried a page the page never cites and 073 held working notes --
# so the field was removed on 2026-12-14 and an unknown key is now an error.
TOP_KEYS = {'schema', 'number', 'slug', 'name_ar', 'name_en', 'era', 'dynasty',
            'sections', 'references', 'image_credits', 'open_questions',
            'page_title', 'meta_description', 'stats', 'status', 'status_note',
            'provenance', 'order', 'era_order', 'home_card', 'source_notes',
            'dynasty_note', 'map'}
SEC_KEYS = {'id', 'title', 'banner', 'images', 'paragraphs', 'narration',
            'banner_slot', 'image_slot', 'narration_chars', 'embed_src',
            'embed_title', 'embed_ratio'}
# 'holder': اسم صاحب الرأي على الفقرة، مكتوب في الداتا عشان يعيش بعد إعادة بناء
# الصفحة (كان في رأس الكرت في الماركب بس، وأول بناء بيمسحه).
PARA_KEYS = {'text', 'badge', 'refs', 'holder'}
STAT_KEYS = {'label', 'value', 'refs'}
REF_KEYS = {'id', 'citation', 'url', 'anchor'}


def unknown_keys(d):
    """(label, key) for every key the schema does not declare."""
    out = []
    for k in d:
        if k not in TOP_KEYS:
            out.append(('file', k))
    for s in d.get('sections') or []:
        for k in s:
            if k not in SEC_KEYS:
                out.append(('section %s' % s.get('id'), k))
        for p in s.get('paragraphs') or []:
            for k in p:
                if k not in PARA_KEYS:
                    out.append(('section %s paragraph' % s.get('id'), k))
    for st in d.get('stats') or []:
        for k in st:
            if k not in STAT_KEYS:
                out.append(('stat %r' % st.get('label'), k))
    for r in d.get('references') or []:
        for k in r:
            if k not in REF_KEYS:
                out.append(('reference %s' % r.get('id'), k))
    return out


def norm(rid):
    s = str(rid)
    return s[1:] if s.startswith('r') else s

def check(path):
    errs, warns = [], []
    d = json.load(open(path, encoding='utf-8'))
    slug = d.get('slug')
    if d.get('schema') != 'per-ankh-king-content/1':
        # promoted from a warning on 2026-12-12: fifteen of twenty files carried a
        # wrong schema key and nobody noticed, because a warning is a line nobody
        # has to act on
        errs.append('schema key missing or wrong: %r' % d.get('schema'))
    if not slug or not os.path.isdir(os.path.join(ROOT, 'kings', slug)):
        errs.append('page directory missing for slug %r' % slug)
    refs = d.get('references') or []
    ids = [norm(r.get('id')) for r in refs]
    declares_status = any('حال المصادر' in (s.get('title') or '') for s in d.get('sections') or [])
    # A king known from one source has one source. Failing the build over the
    # count does not produce better sourcing: it produces a page that never ships
    # or a reference invented to satisfy a number. The count is reported, in a
    # list at the end, and the build passes.
    if len(ids) < 3:
        warns.append('fewer than three references (%d)%s' % (
            len(ids), ' - page states its sourcing status' if declares_status else ''))
    # two numbering series side by side: the Egyptian source as [ب1], the foreign
    # ones as [1], [2], … and a later addition as [1a], [2a]. Each runs from one.
    series = {}
    for i in ids:
        m = re.match(r'^([^0-9]*)([0-9]+)([^0-9]*)$', i)
        if not m:
            errs.append('reference id %r is not a number with an optional prefix' % i)
            continue
        series.setdefault((m.group(1), m.group(3)), []).append(int(m.group(2)))
    for key, nums in series.items():
        if nums != list(range(1, len(nums) + 1)):
            # A prefixed series keeps the source's own numbering: S1, S3, S5 are
            # the Egyptian sources that survived, and the gaps are sources that
            # were removed, not numbering that broke. Only the plain series has
            # to run without holes.
            if key == ('', ''):
                errs.append('reference ids not sequential: %s' % nums)
            else:
                warns.append('reference ids have gaps in the %r series: %s' % (
                    (key[0] or '') + 'n' + (key[1] or ''), nums))
    for r in refs:
        if not (r.get('citation') or r.get('text')):
            errs.append('reference %s has no citation text' % r.get('id'))
        if not r.get('url'):
            warns.append('reference %s has no url' % r.get('id'))
    cited = {}
    for s in d.get('sections') or []:
        sid = s.get('id')
        if not s.get('title'):
            errs.append('section %s has no title' % sid)
        paras = s.get('paragraphs') or []
        for p in paras:
            t = p.get('text') or ''
            if not t.strip():
                errs.append('section %s has an empty paragraph' % sid)
            if any(n in t for n in NOISE):
                errs.append('section %s paragraph contains player text' % sid)
            # A paragraph carries one badge, or several since 25 Dec (066 s2 needs
            # «لم يُتحقق منه» beside «محل خلاف»): each name is checked on its own.
            b = p.get('badge')
            for name in (b if isinstance(b, list) else [b]):
                if name and name not in BADGES:
                    warns.append('section %s has unknown badge %r' % (sid, name))
        if not paras and not s.get('narration'):
            warns.append('section %s has no paragraphs and no narration' % sid)
        if not (s.get('narration') or '').strip():
            warns.append('section %s has no narration text' % sid)
    for st in d.get('stats') or []:
        if not st.get('refs'):
            warns.append('stat %r has no reference' % st.get('label'))

    # Every place a reference can be attached, found by walking the document
    # instead of by naming the places we happen to use today. Until 2026-12-13
    # the collector read paragraphs only, so a reference cited from a stat looked
    # unused: the cleanup pass deleted صالح ص250 from 045-snwsrt-alawl while the
    # stat still pointed at its old id, and every check stayed green. A collector
    # that names its places has the same hole the moment a new place appears.
    cited = {}

    def collect(o, path):
        if isinstance(o, dict):
            if 'refs' in o:
                for r in o.get('refs') or []:
                    cited.setdefault(norm(r), set()).add((path or 'file') + '.refs')
            for k, v in o.items():
                collect(v, path + '.' + k if path else k)
        elif isinstance(o, list):
            for x in o:
                collect(x, path + '[]')

    collect(d, '')
    # A source whose pages were opened and read informed the page even when no
    # single sentence carries its marker: the pages introduce that block as
    # «مصادر فتحتُ صفحاتها وقرأتها». Removing it would make the page look thinner
    # than it is, so the count is reported and the build passes.
    for i in ids:
        if i not in cited:
            warns.append('reference %s is listed but never cited' % i)
    # «؟» is the editorial sign for an uncertain reading - «مشكوك فيه [؟]» - and
    # the sentence around it says so. It is not a reference number.
    for r in sorted(cited):
        if r not in ids and r != '؟':
            errs.append('citation to undefined reference %s (from %s)' % (r, ', '.join(sorted(cited[r]))))
    # A reference cited only from a stat is counted as cited here and printed
    # nowhere: the renderer draws a stat as label and value with no footnote
    # marker. Say so instead of letting the check and the page agree with each
    # other about a citation the reader cannot see.
    for r in sorted(cited):
        if r in ids and cited[r] == {'stats[].refs'}:
            warns.append('reference %s is cited only from a stat, and the page prints no stat footnote' % r)
    # A key nobody declared cannot be validated. An unexpected key is an error,
    # not something to ignore: the next citation-bearing field to appear will be
    # caught here rather than by a person reading the output.
    for label, k in unknown_keys(d):
        errs.append('%s has an unknown key %r' % (label, k))
    return errs, warns

def main(argv):
    paths = ([os.path.join(ROOT, 'data/kings/%s.json' % a) for a in argv] if argv
             else sorted(p for p in glob.glob(os.path.join(ROOT, 'data/kings/*.json'))
                         if not p.endswith(('index.json', 'old-kingdom.json')) and '.images.' not in p))
    bad = 0
    for p in paths:
        if not os.path.exists(p):
            print('MISSING', p); bad += 1; continue
        errs, warns = check(p)
        name = os.path.basename(p)
        status = 'FAIL' if errs else ('warn' if warns else 'ok')
        print('%-4s %s' % (status, name))
        for e in errs: print('       error:', e)
        for w in warns: print('       warn :', w)
        if errs: bad += 1
    # the reference count, as a list to look at rather than a verdict
    thin = []
    for p in paths:
        if not os.path.exists(p): continue
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        n = len(d.get('references') or [])
        if n < 3:
            thin.append((os.path.basename(p), n))
    print('\n%d files checked, %d with errors' % (len(paths), bad))
    if thin:
        print('pages standing on one or two references (%d): %s' % (
            len(thin), ', '.join('%s(%d)' % (n, c) for n, c in thin)))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
