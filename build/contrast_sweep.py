#!/usr/bin/env python3
"""Measure every page's contrast in a handful of Chrome launches, not one per page.

One Chrome start costs about three seconds, so 290 pages one at a time is a quarter
of an hour. This loads the pages as same-origin iframes in one document and runs the
same measurement inside each one, so the cost is the pages' own load time.

  python3 build/contrast_sweep.py                 # every page, batched
  python3 build/contrast_sweep.py --batch 20      # iframes per launch
"""
import glob, json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8790
CHROME = 'google-chrome'
THRESHOLD = 4.5

MEASURE = r"""
function measure(doc){
  function parse(c){var m=c.match(/[\d.]+/g);if(!m)return null;return [+m[0],+m[1],+m[2],m[3]===undefined?1:+m[3]];}
  function effBg(el,win){var layers=[];var n=el;
    while(n&&n.nodeType===1){var cs=win.getComputedStyle(n);
      if(cs.backgroundImage&&cs.backgroundImage!=='none') return null;
      var c=parse(cs.backgroundColor);
      if(c&&c[3]>0){layers.push(c);if(c[3]>=0.99)break;} n=n.parentElement;}
    var base=[255,255,255];
    for(var i=layers.length-1;i>=0;i--){var l=layers[i];var a=l[3];
      base=[Math.round(l[0]*a+base[0]*(1-a)),Math.round(l[1]*a+base[1]*(1-a)),Math.round(l[2]*a+base[2]*(1-a))];}
    return base;}
  function lum(rgb){function f(v){v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);}
    return 0.2126*f(rgb[0])+0.7152*f(rgb[1])+0.0722*f(rgb[2]);}
  function ratio(a,b){var l1=Math.max(a,b),l2=Math.min(a,b);return (l1+0.05)/(l2+0.05);}
  var win=doc.defaultView, out=[], seen=0, unmeasured=0, b1=0,b2=0,b3=0;
  var els=doc.querySelectorAll('body *');
  for(var i=0;i<els.length;i++){
    var e=els[i];
    if(e.closest('script,style,noscript,dialog')) continue;
    var own='';
    for(var k=0;k<e.childNodes.length;k++){var c=e.childNodes[k];if(c.nodeType===3)own+=c.nodeValue;}
    own=own.replace(/\s+/g,' ').trim();
    if(own.length<2) continue;
    var cs=win.getComputedStyle(e);
    if(cs.visibility==='hidden'||cs.display==='none') continue;
    if(!e.getClientRects().length){unmeasured++;continue;}
    var op=parseFloat(cs.opacity); if(op===0){unmeasured++;continue;}
    var isSvg=(e.namespaceURI==='http://www.w3.org/2000/svg');
    var fg=parse(isSvg?(cs.fill||cs.color):cs.color);
    if(!fg||fg[3]===0){unmeasured++;continue;}
    var bg=effBg(e,win);
    if(bg===null){unmeasured++;continue;}
    var r=ratio(lum(fg),lum(bg));
    seen++;
    if(r<4.5){
      if(r<2)b1++;else if(r<3)b2++;else b3++;
      if(out.length<200) out.push({tag:e.tagName,cls:String(e.className||'').slice(0,30),
        ratio:Math.round(r*100)/100,fg:cs.color,bg:'rgb('+bg.join(',')+')',text:own.slice(0,50)});
    }
  }
  return {seen:seen,unmeasured:unmeasured,bands:{under2:b1,from2to3:b2,from3to45:b3},out:out};
}
"""


def run_batch(pages):
    rows = []
    iframes = '\n'.join('<iframe data-p="%s" src="/%s" width="1440" height="900"></iframe>' % (p, p) for p in pages)
    script = """<script>%s
window.addEventListener('load', function(){
  var fs=[].slice.call(document.querySelectorAll('iframe'));
  var done=0, res={};
  function fin(){done++; if(done<fs.length) return;
    document.title='R='+JSON.stringify(res);}
  fs.forEach(function(f){
    var go=function(){ try{ res[f.dataset.p]=measure(f.contentDocument); }catch(e){ res[f.dataset.p]={error:String(e)}; } fin(); };
    if(f.contentDocument && f.contentDocument.readyState==='complete') setTimeout(go,400);
    else { f.onload=function(){ setTimeout(go,400); }; }
  });
});</script>""" % MEASURE
    html = '<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0}iframe{border:0;display:block;width:1440px;height:900px}</style></head><body>%s%s</body></html>' % (iframes, script)
    probe = os.path.join(ROOT, '_sweep.html')
    open(probe, 'w', encoding='utf-8').write(html)
    url = 'http://127.0.0.1:%d/_sweep.html' % PORT
    r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                        '--virtual-time-budget=60000', '--window-size=1440,900', '--dump-dom', url],
                       capture_output=True, text=True)
    os.remove(probe)
    import re
    m = re.search(r'<title>R=(.*?)</title>', r.stdout, re.S)
    if not m:
        return None
    return json.loads(m.group(1))


def main(argv):
    batch = 8
    for a in argv:
        if a.startswith('--batch='):
            batch = int(a.split('=', 1)[1])
    pages = sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                   if '/node_modules/' not in p and '/.git/' not in p)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'],
                           cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    total = {'seen': 0, 'unmeasured': 0, 'b1': 0, 'b2': 0, 'b3': 0}
    bad_pages = []
    rows = []
    try:
        for i in range(0, len(pages), batch):
            chunk = pages[i:i + batch]
            res = run_batch(chunk)
            if res is None:
                print('batch %d-%d: no result' % (i, i + len(chunk))); continue
            for p, r in res.items():
                if 'error' in r:
                    print('  ERR', p, r['error']); continue
                b = r['bands']
                total['seen'] += r['seen']; total['unmeasured'] += r['unmeasured']
                total['b1'] += b['under2']; total['b2'] += b['from2to3']; total['b3'] += b['from3to45']
                if b['under2']:
                    bad_pages.append((p, b['under2']))
                for o in r['out']:
                    rows.append(dict(page=p, **o))
            print('batch %d/%d done' % (i + len(chunk), len(pages)), flush=True)
    finally:
        srv.terminate()
    json.dump({'pages': len(pages), 'total': total, 'bad_pages': bad_pages, 'rows': rows},
              open('/tmp/contrast_sweep.json', 'w'), ensure_ascii=False, indent=1)
    print('PAGES %d | measured %d | unmeasurable %d | under 2:1 = %d | 2-3 = %d | 3-4.5 = %d'
          % (len(pages), total['seen'], total['unmeasured'], total['b1'], total['b2'], total['b3']))
    print('pages with text under 2:1: %d' % len(bad_pages))
    for p, n in sorted(bad_pages, key=lambda x: -x[1])[:15]:
        print('   %-52s %d' % (p, n))


if __name__ == '__main__':
    main(sys.argv[1:])
