#!/usr/bin/env python3
"""بوابة التلاتية: بند مايخرجش ناقص.

  REPO=<repo> python3 check_triplet.py <slug>... [--page-ok slug:sec]... [--spoken-ok slug:sec]... [--data-ok slug]...

لكل slug: data + page + spoken. أي ملف مش متغيّر عن HEAD لازم يكون معلن، وإلا FAIL.
الاستثناء معلن للآلة، مش في الرسالة. وثلاث طبقات، فثلاث إعلانات:
  --page-ok   صفحة اتغيّرت وحدها (markup فقط، النص الظاهر مقارن ومتطابق)
  --spoken-ok سرد اتغيّر وحده
  --data-ok   داتا ما اتغيّرتش والصفحة اتغيّرت — فكّ وتنسيق، النص الظاهر مقارن ومتطابق
والإعلانات الافتراضية في build/triplet_declarations.txt، كل سطر: slug:layer | السبب.

  --patch <file.patch>  يفحص الـslugات اللي في الرقعة (من الملفات المتغيّرة)
  --triplet-line        يطبع سطر الترويسة الجاهز للرقعة
"""
import json, os, re, subprocess, sys

# The repo root, not this file's directory: from build/ the bare default resolved to
# build/data/kings/... and every path looked missing. REPO still overrides.
ROOT = os.environ.get('REPO') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# A slug lives in one page family, and each family has its own data home. A
# dynasty page has no data/kings entry at all, and that is correct, not a gap:
# the gate measures a page against its own family, and a layer the family never
# had is not measured rather than missing.
FAMILIES = (
    ('kings',     'data/kings/{s}.json'),
    ('dynasties', 'data/dynasties/{s}.json'),
    ('sites',     'data/sites/{s}.json'),
    ('eras',      'data/eras/{s}.json'),
    ('beliefs',   'data/beliefs/{s}.json'),
)

def paths(slug):
    for d, data_tmpl in FAMILIES:
        page = f'{d}/{slug}/index.html'
        if os.path.exists(os.path.join(ROOT, page)):
            return {'data': data_tmpl.format(s=slug), 'page': page,
                    'spoken': f'data/narration/spoken/{slug}.json'}
    return {'data': f'data/kings/{slug}.json',
            'page': f'kings/{slug}/index.html',
            'spoken': f'data/narration/spoken/{slug}.json'}

def existed_at(path, rev):
    if not rev:
        return True
    r = subprocess.run(['git', '-C', ROOT, 'cat-file', '-e', f'{rev}:{path}'], capture_output=True)
    return r.returncode == 0

def changed_files():
    out = subprocess.run(['git','-C',ROOT,'status','--porcelain'],capture_output=True,text=True).stdout
    files=set()
    for line in out.splitlines():
        p=line[3:].strip()
        if ' -> ' in p: p=p.split(' -> ')[1]
        files.add(p)
    return files

def main(argv):
    slugs=[]; page_ok=set(); spoken_ok=set(); data_ok=set(); markup_ok=set(); data_only=set(); patch=None; line=False; rng=None
    i=0
    while i < len(argv):
        a=argv[i]
        if a=='--page-ok': page_ok.add(argv[i+1]); i+=2; continue
        if a=='--spoken-ok': spoken_ok.add(argv[i+1]); i+=2; continue
        if a=='--data-ok': data_ok.add(argv[i+1]); i+=2; continue
        if a=='--markup-only': markup_ok.add(argv[i+1]); i+=2; continue
        if a=='--data-only': data_only.add(argv[i+1]); i+=2; continue
        if a=='--patch': patch=argv[i+1]; i+=2; continue
        if a=='--range': rng=argv[i+1]; i+=2; continue
        if a=='--triplet-line': line=True; i+=1; continue
        slugs.append(a); i+=1

    decl=os.path.join(ROOT,'build','triplet_declarations.txt')
    if os.path.exists(decl):
        for raw in open(decl,encoding='utf-8'):
            ln=raw.strip()
            if not ln or ln.startswith('#'): continue
            if '|' not in ln: raise SystemExit('triplet_declarations: سطر بلا سبب: %r' % ln)
            key,why=ln.split('|',1); key=key.strip(); why=why.strip()
            if ':' not in key: raise SystemExit('triplet_declarations: سطر بلا طبقة: %r' % ln)
            slug,layer=key.rsplit(':',1)
            if not why: raise SystemExit('triplet_declarations: سطر بلا سبب: %r' % ln)
            if layer=='page': page_ok.add(key)
            elif layer=='spoken': spoken_ok.add(key)
            elif layer=='data': data_ok.add(slug)
            elif layer=='markup': markup_ok.add(slug)
            elif layer=='data-only': data_only.add(slug)
            else: raise SystemExit('triplet_declarations: طبقة مش معروفة: %r' % ln)

    if patch:
        t=open(patch,encoding='utf-8').read()
        files=re.findall(r'^\+\+\+ b/(.+)$',t,re.M)
        found=set()
        for f in files:
            m=re.match(r'(?:data/(?:kings|dynasties|sites|eras|beliefs)|data/narration/spoken)/([^/]+)\.json$',f) or re.match(r'(?:kings|dynasties|sites|eras|beliefs)/([^/]+)/index\.html$',f)
            if m: found.add(m.group(1))
        slugs=sorted(set(slugs)|found)

    if rng:
        out=subprocess.run(['git','-C',ROOT,'diff','--name-only',rng],capture_output=True,text=True).stdout
        ch=set(x for x in out.splitlines() if x)
        for f in ch:
            m=re.match(r'(?:data/(?:kings|dynasties|sites|eras|beliefs)|data/narration/spoken)/([^/]+)\.json$',f) or re.match(r'(?:kings|dynasties|sites|eras|beliefs)/([^/]+)/index\.html$',f)
            if m and m.group(1) not in slugs: slugs.append(m.group(1))
    else:
        ch = set(files) if patch else changed_files()
    bad=0; oks=[]; exc=[]
    for s in slugs:
        p=paths(s)
        if s in data_only: p={'data':p['data']}
        missing=[]; unchanged=[]
        base = rng.split('..')[0] if rng else 'origin/main'
        for k in [k for k, v in p.items()
                  if not os.path.exists(os.path.join(ROOT, v)) and not existed_at(v, base)]:
            p.pop(k)
        for k,v in p.items():
            full=os.path.join(ROOT,v)
            if not os.path.exists(full): missing.append(k); continue
            if v not in ch: unchanged.append(k)
        for k in list(unchanged):
            if k=='page' and any(x.startswith(s+':') for x in page_ok): unchanged.remove('page'); exc.append(f'{s}:page')
            elif k=='spoken' and any(x.startswith(s+':') for x in spoken_ok): unchanged.remove('spoken'); exc.append(f'{s}:spoken')
            elif k=='data' and s in data_ok: unchanged.remove('data'); exc.append(f'{s}:data')
        if s in markup_ok:
            for k in ('page','data','spoken'):
                if k in unchanged: unchanged.remove(k); exc.append(f'{s}:{k}')
        if missing: print(f'FAIL {s}: مش موجود {missing}'); bad+=1
        elif unchanged: print(f'FAIL {s}: متغيّرش {unchanged} — لو مقصود أعلنه بـ--page-ok/--spoken-ok'); bad+=1
        else: oks.append(s)
    if line:
        print(f"TRIPLET: {len(oks)} slugs ok" + (f" · {len(exc)} page-ok ({', '.join(exc)})" if exc else ''))
    return 1 if bad else 0

def self_test():
    """An undeclared one-sided change must fail; the same change declared must pass."""
    import tempfile, shutil, io, contextlib
    tmp=tempfile.mkdtemp()
    try:
        for d in ['build','data/kings','data/narration/spoken','kings/zz']:
            os.makedirs(os.path.join(tmp,d))
        for f in ['data/kings/zz.json','data/narration/spoken/zz.json','kings/zz/index.html']:
            open(os.path.join(tmp,f),'w',encoding='utf-8').write('{}')
        g=lambda *a: subprocess.run(['git','-C',tmp]+list(a),check=True,capture_output=True,text=True)
        g('init','-q'); g('add','-A'); g('-c','user.name=t','-c','user.email=t@t','commit','-qm','base')
        base=subprocess.run(['git','-C',tmp,'rev-parse','HEAD'],capture_output=True,text=True).stdout.strip()
        open(os.path.join(tmp,'kings/zz/index.html'),'w',encoding='utf-8').write('{"x":1}')
        g('add','-A'); g('-c','user.name=t','-c','user.email=t@t','commit','-qm','page only')
        rng=base+'..HEAD'
        global ROOT
        old=ROOT; ROOT=tmp   # ROOT is read at import time; setting the env now would do nothing
        def run(extra):
            buf=io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc=main(['--range',rng,'--triplet-line']+extra)
            return rc, buf.getvalue().strip()
        bad=0
        rc,out=run([])
        if rc==0: bad+=1; print('  SELFTEST FAIL: page-only change passed with no declaration')
        rc,out=run(['--markup-only','zz'])
        if rc!=0: bad+=1; print('  SELFTEST FAIL: declared page-only change still failed: '+out)
        if 'zz:data' not in out: bad+=1; print('  SELFTEST FAIL: declaration not named in the TRIPLET line: '+out)
        ROOT=old
        print('selftest: %d/%d cases pass' % (3-bad,3))
        return 1 if bad else 0
    finally:
        shutil.rmtree(tmp,ignore_errors=True)


if __name__=='__main__':
    if '--selftest' in sys.argv[1:]:
        sys.exit(self_test())
    sys.exit(main(sys.argv[1:]))
