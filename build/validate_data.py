#!/usr/bin/env python3
"""Validate king content data files against the contract.

  python3 build/validate_data.py [slug ...]

Exit code 1 if any file has an error. Warnings do not fail the run.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BADGES = {'موثّق', 'محل خلاف', 'لم يُتحقق منه'}
NOISE = ('استمع لهذا القسم', 'صوت اصطناعي')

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
    if len(ids) < 3:
        (warns if declares_status else errs).append(
            'fewer than three references (%d)%s' % (len(ids), ' - page states its sourcing status' if declares_status else ''))
    if ids != [str(i + 1) for i in range(len(ids))]:
        # promoted from a warning on 2026-12-12: fourteen of twenty files carried
        # gaps in their reference ids, and a warning never failed a batch
        errs.append('reference ids not sequential: %s' % ids)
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
            b = p.get('badge')
            if b and b not in BADGES:
                warns.append('section %s has unknown badge %r' % (sid, b))
            for r in p.get('refs') or []:
                cited[norm(r)] = cited.get(norm(r), 0) + 1
        if not paras and not s.get('narration'):
            warns.append('section %s has no paragraphs and no narration' % sid)
        if not (s.get('narration') or '').strip():
            warns.append('section %s has no narration text' % sid)
    for st in d.get('stats') or []:
        if not st.get('refs'):
            warns.append('stat %r has no reference' % st.get('label'))
        # a stat's footnote number is a citation, so it counts as one. Until
        # 2026-12-13 this loop ran after the two checks below and never fed
        # `cited`, so a reference cited only from a stat looked unused: the
        # cleanup pass deleted صالح ص250 from 045-snwsrt-alawl while the stat
        # still pointed at its old id, and every check stayed green.
        for r in st.get('refs') or []:
            cited[norm(r)] = cited.get(norm(r), 0) + 1
    for i in ids:
        if cited.get(i, 0) == 0:
            errs.append('reference %s is listed but never cited' % i)
    for r in cited:
        if r not in ids:
            errs.append('citation to undefined reference %s' % r)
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
    print('\n%d files checked, %d with errors' % (len(paths), bad))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
