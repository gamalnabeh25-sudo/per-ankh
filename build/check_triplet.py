#!/usr/bin/env python3
"""بوابة التلاتية: بند مايخرجش ناقص.

  REPO=<repo> python3 check_triplet.py <slug>... [--page-ok slug:sec]... [--spoken-ok slug:sec]...

لكل slug: data + page + spoken. أي ملف مش متغيّر عن HEAD لازم يكون معلن
بـ--page-ok أو --spoken-ok، وإلا FAIL. الاستثناء معلن للآلة، مش في الرسالة.

  --patch <file.patch>  يفحص الـslugات اللي في الرقعة (من الملفات المتغيّرة)
  --triplet-line        يطبع سطر الترويسة الجاهز للرقعة
"""
import json, os, re, subprocess, sys

# The repo root, not this file's directory: from build/ the bare default resolved to
# build/data/kings/... and every path looked missing. REPO still overrides.
ROOT = os.environ.get('REPO') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def paths(slug):
    return {'data': f'data/kings/{slug}.json',
            'page': f'kings/{slug}/index.html',
            'spoken': f'data/narration/spoken/{slug}.json'}

def changed_files():
    out = subprocess.run(['git','-C',ROOT,'status','--porcelain'],capture_output=True,text=True).stdout
    files=set()
    for line in out.splitlines():
        p=line[3:].strip()
        if ' -> ' in p: p=p.split(' -> ')[1]
        files.add(p)
    return files

def main(argv):
    slugs=[]; page_ok=set(); spoken_ok=set(); data_only=set(); patch=None; line=False; rng=None
    i=0
    while i < len(argv):
        a=argv[i]
        if a=='--page-ok': page_ok.add(argv[i+1]); i+=2; continue
        if a=='--spoken-ok': spoken_ok.add(argv[i+1]); i+=2; continue
        if a=='--data-only': data_only.add(argv[i+1]); i+=2; continue
        if a=='--patch': patch=argv[i+1]; i+=2; continue
        if a=='--range': rng=argv[i+1]; i+=2; continue
        if a=='--triplet-line': line=True; i+=1; continue
        slugs.append(a); i+=1

    if patch:
        t=open(patch,encoding='utf-8').read()
        files=re.findall(r'^\+\+\+ b/(.+)$',t,re.M)
        found=set()
        for f in files:
            m=re.match(r'(?:data/kings|data/narration/spoken)/([^/]+)\.json$',f) or re.match(r'kings/([^/]+)/index\.html$',f)
            if m: found.add(m.group(1))
        slugs=sorted(set(slugs)|found)

    if rng:
        out=subprocess.run(['git','-C',ROOT,'diff','--name-only',rng],capture_output=True,text=True).stdout
        ch=set(x for x in out.splitlines() if x)
        for f in ch:
            m=re.match(r'(?:data/kings|data/narration/spoken)/([^/]+)\.json$',f) or re.match(r'kings/([^/]+)/index\.html$',f)
            if m and m.group(1) not in slugs: slugs.append(m.group(1))
    else:
        ch = set(files) if patch else changed_files()
    bad=0; oks=[]; exc=[]
    for s in slugs:
        p=paths(s)
        if s in data_only: p={'data':p['data']}
        missing=[]; unchanged=[]
        for k,v in p.items():
            full=os.path.join(ROOT,v)
            if not os.path.exists(full): missing.append(k); continue
            if v not in ch: unchanged.append(k)
        for k in list(unchanged):
            if k=='page' and any(x.startswith(s+':') for x in page_ok): unchanged.remove('page'); exc.append(f'{s}:page')
            elif k=='spoken' and any(x.startswith(s+':') for x in spoken_ok): unchanged.remove('spoken'); exc.append(f'{s}:spoken')
        if missing: print(f'FAIL {s}: مش موجود {missing}'); bad+=1
        elif unchanged: print(f'FAIL {s}: متغيّرش {unchanged} — لو مقصود أعلنه بـ--page-ok/--spoken-ok'); bad+=1
        else: oks.append(s)
    if line:
        print(f"TRIPLET: {len(oks)} slugs ok" + (f" · {len(exc)} page-ok ({', '.join(exc)})" if exc else ''))
    return 1 if bad else 0

if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
