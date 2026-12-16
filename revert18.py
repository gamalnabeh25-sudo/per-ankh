import json, re, os

ROOT = '/home/sandbox/repos/wt-base'
OLD = 'ما لا نعرفه'
lines = [l.strip() for l in open('/tmp/cards19.txt', encoding='utf-8') if l.strip()]
done = []
for ln in lines:
    m = re.match(r'kings/([^/]+)/banners/(b\d+)\s+card\((\d+), (.+?)\)\s+page\((\d+), (.+?)\)$', ln)
    if not m:
        print('SKIP unparsed:', ln)
        continue
    slug, banner, num, cardtitle, pagenum, newtitle = m.groups()
    if slug == '037-qa-ka-ra-eby':
        continue
    page = os.path.join(ROOT, 'kings', slug, 'index.html')
    t = open(page, encoding='utf-8').read()
    sid = None
    for mm in re.finditer(r'<details[^>]*\bid="([^"]+)"[^>]*>([\s\S]*?)</details>', t):
        if 'banners/%s.jpg' % banner in mm.group(2):
            sid = mm.group(1)
            break
    if sid is None:
        print('NO SECTION for', slug, banner)
        continue
    target = '<span class="pa-sec-t">%s</span>' % newtitle
    if t.count(target) != 1:
        print('TITLE MATCH %d for %s %s' % (t.count(target), slug, sid))
    t2 = t.replace(target, '<span class="pa-sec-t">%s</span>' % OLD, 1)
    # the player's map must say what the page says
    pat = re.compile(r'("%s":\s*\[")%s("\s*,\s*\d+\])' % (re.escape(sid), re.escape(newtitle)))
    t2, nmap = pat.subn(r'\g<1>%s\g<2>' % OLD, t2)
    open(page, 'w', encoding='utf-8').write(t2)
    # data
    dpath = os.path.join(ROOT, 'data/kings/%s.json' % slug)
    d = open(dpath, encoding='utf-8').read()
    dpat = re.compile(r'("id":\s*"%s"[^{}]{0,220}?"title":\s*)"[^"]*"' % re.escape(sid))
    d2, ndata = dpat.subn(r'\g<1>"%s"' % OLD, d, count=1)
    if ndata:
        open(dpath, 'w', encoding='utf-8').write(d2)
    # spoken heading
    spath = os.path.join(ROOT, 'data/narration/spoken/%s.json' % slug)
    nspk = 0
    if os.path.exists(spath):
        s = open(spath, encoding='utf-8').read()
        spat = re.compile(r'("id":\s*"%s"[^{}]{0,120}?"heading":\s*)"[^"]*"' % re.escape(sid))
        s2, nspk = spat.subn(r'\g<1>"%s"' % OLD, s, count=1)
        if nspk:
            open(spath, 'w', encoding='utf-8').write(s2)
    done.append((slug, sid, num, newtitle, nmap, ndata, nspk))

print('reverted %d sections' % len(done))
for r in done:
    print('%-26s %-5s #%-2s map=%d data=%d spoken=%d  <- %s' % (r[0], r[1], r[2], r[4], r[5], r[6], r[3][:40]))
