#!/usr/bin/env python3
"""Read every word on a page the way a visitor does, and fail the ones they cannot.

A colour is only readable against what is actually painted behind it. A card or a
box can set its own dark ink and still lose it to a section rule with a stronger
selector, which is how the mizan al-adilla boxes on 001-narmr ended up at 1.1:1.

So this walks the real page in Chrome, composites each element's background up
through its ancestors to the colour that ends up on screen, and compares it with
the element's own colour. Threshold 4.5:1 (WCAG AA for body text).

  python3 build/check_contrast.py kings/001-narmr/index.html
  python3 build/check_contrast.py --all          # every page under kings/, sites/, etc.

Exit 1 if any text is below the threshold.
"""
import glob, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = 'google-chrome'
PORT = 8771
THRESHOLD = 4.5

JS = r"""<script>setTimeout(function(){
function parse(c){var m=c.match(/[\d.]+/g);if(!m)return null;return [+m[0],+m[1],+m[2],m[3]===undefined?1:+m[3]];}
function effBg(el){var layers=[];var n=el;
  while(n&&n.nodeType===1){var cs=getComputedStyle(n);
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
// A collapsed tab is still a page a visitor opens. Reveal every hidden section and hidden
// panel before measuring: the atlas card on / sits on a cream panel at 1.08:1 inside
// #learning-details, which is display:none until «التعلم والاختبار» is clicked, so the gate
// counted it as unmeasurable and reported a clean page.
var revealed=0;
var secs=document.querySelectorAll('.content-section');
for(var i=0;i<secs.length;i++){
  if(!secs[i].getClientRects().length||getComputedStyle(secs[i]).display==='none'){
    secs[i].style.display='block';secs[i].classList.add('active-section');revealed++;}
}
var hid=document.querySelectorAll('[hidden]');
for(var i=0;i<hid.length;i++){ if(!hid[i].closest('dialog')){hid[i].hidden=false;revealed++;} }
var out=[],seen=0,unmeasured=0;
var els=document.querySelectorAll('body *');
for(var i=0;i<els.length;i++){
  var e=els[i];
  if(e.closest('script,style,noscript,dialog')) continue;
  var own='';
  for(var k=0;k<e.childNodes.length;k++){var c=e.childNodes[k];if(c.nodeType===3)own+=c.nodeValue;}
  own=own.replace(/\s+/g,' ').trim();
  if(own.length<2) continue;
  var cs=getComputedStyle(e);
  if(cs.visibility==='hidden'||cs.display==='none') continue;
  // A hidden copy of the same text (a mobile variant inside a display:none parent,
  // a collapsed section) is not what a visitor sees. Measure what is rendered.
  if(!e.getClientRects().length){unmeasured++;continue;}
  var op=parseFloat(cs.opacity); if(op===0) continue;
  var isSvg=(e.namespaceURI==='http://www.w3.org/2000/svg');
  var fg=parse(isSvg?(cs.fill||cs.color):cs.color);
  var fill=cs.webkitTextFillColor||'';
  if(!fg||fg[3]===0) {unmeasured++;continue;}
  if(fill && /rgba\(\s*0\s*,\s*0\s*,\s*0\s*,\s*0\s*\)/.test(fill)) {unmeasured++;continue;}
  var bg=effBg(e);
  if(bg===null){unmeasured++;continue;}
  var r=ratio(lum(fg),lum(bg));
  seen++;
  if(r<__T__){
    var sec=(e.closest('details[id]')||{}).id||'';
    out.push({sec:sec,tag:e.tagName,cls:String(e.className||'').slice(0,40),
              ratio:Math.round(r*100)/100,fg:cs.color,bg:'rgb('+bg.join(',')+')',
              dbg:(isSvg?('fill='+cs.fill+' lumFg='+lum(fg).toFixed(3)+' lumBg='+lum(bg).toFixed(3)):''),
              text:own.slice(0,60)});
  }
}
var b1=0,b2=0,b3=0;
for(var i=0;i<out.length;i++){if(out[i].ratio<2)b1++;else if(out[i].ratio<3)b2++;else b3++;}
document.title='R='+JSON.stringify({seen:seen,unmeasured:unmeasured,revealed:revealed,bad:out.length,
  bands:{under2:b1,from2to3:b2,from3to45:b3},out:out.slice(0,400)});
},1100);</script>""".replace('__T__', str(THRESHOLD))


def check(page):
    html = open(page, encoding='utf-8', errors='replace').read()
    d = os.path.dirname(page) or '.'
    import uuid
    name = '_contrast_probe_%s.html' % uuid.uuid4().hex[:8]
    probe = os.path.join(d, name)
    open(probe, 'w', encoding='utf-8').write(html.replace('</body>', JS + '</body>', 1))
    url = 'http://127.0.0.1:%d/%s/%s' % (PORT, d, name)
    r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-sandbox',
                        '--virtual-time-budget=5000', '--window-size=1200,900',
                        '--dump-dom', url], capture_output=True, text=True)
    os.remove(probe)
    m = re.search(r'<title>R=(.*?)</title>', r.stdout, re.S)
    return json.loads(m.group(1)) if m else None


def load_allow(path):
    ok = set()
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split('|')
        if len(parts) >= 3:
            ok.add((parts[0], parts[1], round(float(parts[2]), 1)))
    return ok


def main(argv):
    fail_under = THRESHOLD
    allow_path = None
    for a in argv:
        if a.startswith('--allow='):
            allow_path = a.split('=', 1)[1]
    allowed = load_allow(allow_path) if allow_path else set()
    for a in argv:
        if a.startswith('--fail-under='):
            fail_under = float(a.split('=', 1)[1])
    if '--all' in argv:
        pages = sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                       if '/node_modules/' not in p and '/.git/' not in p)
    else:
        pages = [a for a in argv if not a.startswith('-')]
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'],
                           cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    total_bad = 0
    failing = 0
    try:
        for p in pages:
            res = check(p)
            rel = os.path.relpath(p, ROOT)
            if res is None:
                print('%-46s no result' % rel)
                continue
            total_bad += res['bad']
            b = res.get('bands', {})
            if fail_under >= 4.5:
                over = 0
                for o in res['out']:
                    if round(o['ratio'], 1) <= fail_under:
                        if (rel, o['tag'], round(o['ratio'], 1)) in allowed:
                            continue
                        over += 1
            elif fail_under >= 3:
                over = b.get('under2', 0) + b.get('from2to3', 0)
            else:
                over = b.get('under2', 0)
            failing += over
            print('%-46s %3d measured, %3d unmeasurable, below %.1f:1 = %3d '
                  '(under 2:1 = %d, 2-3 = %d, 3-4.5 = %d)'
                  % (rel, res['seen'], res.get('unmeasured', 0), THRESHOLD, res['bad'],
                     b.get('under2', 0), b.get('from2to3', 0), b.get('from3to45', 0)))
            for o in res['out']:
                print('    %s  %.2f:1  <%s class="%s">  %s  | %s'
                      % (o['sec'] or '-', o['ratio'], o['tag'], o['cls'], o['fg'], o['text']))
    finally:
        srv.terminate()
    print('TOTAL below %.1f:1 = %d, below the gate (%.1f:1) = %d'
          % (THRESHOLD, total_bad, fail_under, failing))
    return 1 if failing else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
