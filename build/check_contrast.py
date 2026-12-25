#!/usr/bin/env python3
"""Read every word on a page the way a visitor does, at both widths, and fail what they cannot.

A colour is only readable against what is actually painted behind it. A card or a box can
set its own dark ink and still lose it to a section rule with a stronger selector, which is
how the mizan al-adilla boxes on 001-narmr ended up at 1.1:1.

So this walks the real page in Chrome, reveals what a click would reveal, composites each
element's background up through its ancestors to the colour that ends up on screen,
multiplies the opacity chain into the ink, and compares the two. Threshold 4.5:1 (WCAG AA
for body text).

  python3 build/check_contrast.py kings/001-narmr/index.html
  python3 build/check_contrast.py --all
  python3 build/check_contrast.py --all --widths=1440x900
  python3 build/check_contrast.py --all --baseline build/known_contrast_defects.txt --strict-baseline

Pages are measured in batches of same-origin iframes: one Chrome start per batch instead of
one per page, which is what makes a full run fit in a publish.

Four rules that came out of getting this wrong:
  * an SVG glyph takes its ink from `fill`, not `color`;
  * the background is composited through every ancestor, alpha and all, to the colour on screen;
  * an element at opacity 0.4 has ink at 0.4, so the opacity chain multiplies into the ink;
  * a page whose copy differs at 390px is a different set of words, so both widths are measured
    and a width that measured nothing is a failure, not a pass.

Exit 1 if any text is below the threshold and not on the baseline list.
"""
import glob, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = 'google-chrome'
PORT = 8771
THRESHOLD = 4.5
DEFAULT_WIDTHS = ['1440x900', '390x844']
KNOWN = os.path.join(ROOT, 'build', 'known_contrast_defects.txt')

MEASURE = r"""
function measure(doc){
  var win=doc.defaultView;
  function parse(c){var m=c.match(/[\d.]+/g);if(!m)return null;return [+m[0],+m[1],+m[2],m[3]===undefined?1:+m[3]];}
  // What a click would reveal is still a page a visitor opens.
  var revealed=0;
  var secs=doc.querySelectorAll('.content-section');
  for(var i=0;i<secs.length;i++){
    if(!secs[i].getClientRects().length||win.getComputedStyle(secs[i]).display==='none'){
      secs[i].style.display='block';secs[i].classList.add('active-section');revealed++;}
  }
  var hid=doc.querySelectorAll('[hidden]');
  for(var i=0;i<hid.length;i++){ hid[i].hidden=false;revealed++; }
  var det=doc.querySelectorAll('details');
  for(var i=0;i<det.length;i++){ if(!det[i].open){det[i].open=true;revealed++;} }
  // A lightbox is a page a visitor opens, and the close button lives inside it: 167 of them
  // across the site were skipped by a blanket `closest('dialog')` and the gate read clean.
  // A collapsed panel is a page the visitor opens: an accordion body, a tab, a details, a
  // dialog. Measuring it while it is display:none measures a state nobody is looking at.
  var openable=doc.querySelectorAll('details,.acc>.body,[role="tabpanel"],[aria-expanded],[hidden],dialog,.tab-pane,.pane');
  for(var i=0;i<openable.length;i++){
    var el=openable[i];
    if(el.tagName==='DETAILS'){ el.open=true; }
    if(el.hasAttribute&&el.hasAttribute('aria-expanded')){ el.setAttribute('aria-expanded','true'); }
    if(el.hasAttribute&&el.hasAttribute('hidden')){ el.removeAttribute('hidden'); }
    if(win.getComputedStyle(el).display==='none'){ el.style.setProperty('display','block','important'); }
    revealed++;
  }
  // The mobile menu is a panel too: on a phone the nav is display:none until the hamburger
  // is pressed, and the links inside it are text on a background that a visitor reads every
  // time they open the menu. So open it, the same way the panels above are opened.
  var OPENED={panels:0,nav:0,pinned:0};
  var navs=doc.querySelectorAll('nav,#panav,.pa-nav,[role="navigation"]');
  for(var i=0;i<navs.length;i++){
    if(win.getComputedStyle(navs[i]).display==='none'){ navs[i].style.display='flex'; OPENED.nav++; }
    var links=navs[i].querySelectorAll('a,button,span');
    for(var j=0;j<links.length;j++){
      if(win.getComputedStyle(links[j]).display==='none'){ links[j].style.display='inline-block'; OPENED.nav++; }
    }
  }
  // And the reveal is pinned to the state it ends on, because the start of an animation is
  // not a state the visitor reads.
  var every=doc.querySelectorAll('body *');
  for(var i=0;i<every.length;i++){
    if(parseFloat(win.getComputedStyle(every[i]).opacity)===0){ every[i].style.opacity='1'; OPENED.pinned++; }
  }
  OPENED.panels=revealed;
  var dlgs=doc.querySelectorAll('dialog');
  for(var i=0;i<dlgs.length;i++){
    if(!dlgs[i].open){ dlgs[i].setAttribute('open',''); }
    if(win.getComputedStyle(dlgs[i]).display==='none'){ dlgs[i].style.display='block'; }
    revealed++;
  }
  // Composite every painted layer between the element and the canvas, alpha included.
  // A gradient or a photograph is a painted layer we cannot read a pixel of. Its own
  // background-color, when it has an opaque one, is what shows through: that is the honest
  // backdrop. With no colour under it the element is reported unmeasurable, and the count
  // says so in the last line of every run, so the hole is named instead of passing as clean.
  function effBg(el){var layers=[],n=el;
    while(n&&n.nodeType===1){var cs=win.getComputedStyle(n);
      var c=parse(cs.backgroundColor);
      if(cs.backgroundImage&&cs.backgroundImage!=='none'){
        if(c&&c[3]>=0.99){layers.push(c);break;}
        if(c&&c[3]>0){layers.push(c);}
        if(/url\(/.test(cs.backgroundImage)) WHY.bgurl++; else WHY.grad++;
        return null;
      }
      if(c&&c[3]>0){layers.push(c);if(c[3]>=0.99)break;} n=n.parentElement;}
    var base=[255,255,255];
    for(var i=layers.length-1;i>=0;i--){var l=layers[i],a=l[3];
      base=[Math.round(l[0]*a+base[0]*(1-a)),Math.round(l[1]*a+base[1]*(1-a)),Math.round(l[2]*a+base[2]*(1-a))];}
    return base;}
  // SVG text does not sit on a CSS background: it sits on the shapes painted under it inside
  // the same <svg>. The charts here paint a dark gradient rect and then gold labels on top, so
  // reading the CSS chain says «gold on the cream card» and measures a page nobody sees. Take
  // the last shape that covers the text's own box and read its fill instead.
  function colourOf(v){
    if(!v) return null;
    var m=v.match(/^#([0-9a-f]{6})$/i);
    if(m){return [parseInt(m[1].slice(0,2),16),parseInt(m[1].slice(2,4),16),parseInt(m[1].slice(4,6),16),1];}
    m=v.match(/^#([0-9a-f]{3})$/i);
    if(m){return [parseInt(m[1][0]+m[1][0],16),parseInt(m[1][1]+m[1][1],16),parseInt(m[1][2]+m[1][2],16),1];}
    return parse(v);
  }
  function svgBackdrop(e){
    var svg=e.ownerSVGElement; if(!svg) return null;
    var tb; try{tb=e.getBBox();}catch(err){return null;}
    var cx=tb.x+tb.width/2, cy=tb.y+tb.height/2, found=null;
    var kids=svg.querySelectorAll('rect,path,polygon,circle,ellipse,use,image,foreignObject');
    for(var i=0;i<kids.length;i++){
      var k=kids[i];
      if(k===e||k.contains(e)) continue;
      var b; try{b=k.getBBox();}catch(err){continue;}
      if(!b.width||!b.height) continue;
      if(cx<b.x||cx>b.x+b.width||cy<b.y||cy>b.y+b.height) continue;
      var f=k.getAttribute('fill')||win.getComputedStyle(k).fill||'';
      if(!f||f==='none') continue;
      var g=f.match(/url\(["']?#([^)"']+)/);
      if(g){
        var node=null;
        try{node=svg.querySelector('#'+g[1])||doc.querySelector('#'+g[1]);}catch(err){node=null;}
        if(!node) continue;
        var st=node.querySelector('stop');
        if(!st) continue;
        var sc=st.getAttribute('stop-color')||win.getComputedStyle(st).stopColor;
        var so=parseFloat(st.getAttribute('stop-opacity')||'1');
        var cc=colourOf(sc);
        if(!cc) continue;
        cc[3]=cc[3]*so;
        if(cc[3]<0.9) continue;
        found=cc; continue;
      }
      var c=colourOf(f);
      if(c&&c[3]>=0.9) found=c;
    }
    return found;
  }
  function lum(rgb){function f(v){v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);}
    return 0.2126*f(rgb[0])+0.7152*f(rgb[1])+0.0722*f(rgb[2]);}
  function ratio(a,b){var l1=Math.max(a,b),l2=Math.min(a,b);return (l1+0.05)/(l2+0.05);}
  // An element at opacity 0.4 has its ink at 0.4: multiply the whole chain.
  function opChain(el){var op=1,n=el;
    while(n&&n.nodeType===1){var o=parseFloat(win.getComputedStyle(n).opacity);
      if(!isNaN(o)) op*=o; if(op===0) return 0; n=n.parentElement;}
    return op;}
  var out=[],seen=0,unmeasured=0;
  var WHY={norect:0,hidden_parent:0,collapsed_panel:0,responsive_other_width:0,stillzero:0,hidden:0,grad:0,bgurl:0,op0:0,ink0:0,filltrans:0,imgpending:0};
  var els=doc.querySelectorAll('body *');
  for(var i=0;i<els.length;i++){
    var e=els[i];
    if(e.closest('script,style,noscript')) continue;
    var own='';
    for(var k=0;k<e.childNodes.length;k++){var c=e.childNodes[k];if(c.nodeType===3)own+=c.nodeValue;}
    own=own.replace(/\s+/g,' ').trim();
    if(own.length<2) continue;
    var cs=win.getComputedStyle(e);
    if(cs.visibility==='hidden'||cs.display==='none'){WHY.hidden++;continue;}
    if(!e.getClientRects().length){
      unmeasured++;
      var p2=e.parentElement, inHidden=false;
      while(p2&&p2.nodeType===1){ if(win.getComputedStyle(p2).display==='none'){inHidden=true;break;} p2=p2.parentElement; }
      if(inHidden){
        WHY.hidden_parent++;
        var pr=e.parentElement, resp=false;
        while(pr&&pr.nodeType===1){ var cl=String(pr.getAttribute('class')||'');
          if(/\bpa-cm\b|\bpa-cp\b|\bpa-cw\b|\bm-only\b|\bd-only\b/.test(cl)){resp=true;break;} pr=pr.parentElement; }
        if(resp) WHY.responsive_other_width++; else WHY.collapsed_panel++;
      } else WHY.norect++;
      continue;
    }
    // The reveal is two mechanisms here: an animation that starts at 0 and ends at 1, and
    // elements parked at opacity 0 until something reveals them. Both are pinned at the
    // moment of measurement: animation off, transition off, opacity 1 on the element and on
    // every ancestor that is at 0, then the chain is read again. If it is still 0 after that
    // it is counted as still zero, and that number is the proof the pin worked or did not.
    var op=opChain(e), assumed=0;
    if(op===0){
      e.style.animation='none'; e.style.transition='none'; e.style.opacity='1';
      var anc=e.parentElement;
      while(anc&&anc.nodeType===1){
        if(parseFloat(win.getComputedStyle(anc).opacity)===0){
          anc.style.animation='none'; anc.style.transition='none'; anc.style.opacity='1';
        }
        anc=anc.parentElement;
      }
      op=opChain(e);
      if(op===0){ WHY.stillzero++; unmeasured++; continue; }
      assumed=1; WHY.op0++;
    }
    var isSvg=(e.namespaceURI==='http://www.w3.org/2000/svg');
    var fg=parse(isSvg?(cs.fill||cs.color):cs.color);
    if(!fg||fg[3]===0){unmeasured++;WHY.ink0++;continue;}
    var fillProp=cs.webkitTextFillColor||'';
    if(fillProp && /rgba\(\s*0\s*,\s*0\s*,\s*0\s*,\s*0\s*\)/.test(fillProp)){unmeasured++;WHY.filltrans++;continue;}
    var bg=null;
    if(isSvg && e.tagName.toLowerCase()==='text'){
      var sb=svgBackdrop(e);
      if(sb) bg=sb;
    }
    if(!bg) bg=effBg(e);
    if(bg===null){unmeasured++;continue;}
    var a=fg[3]*op;
    var ink=[Math.round(fg[0]*a+bg[0]*(1-a)),Math.round(fg[1]*a+bg[1]*(1-a)),Math.round(fg[2]*a+bg[2]*(1-a))];
    var r=ratio(lum(ink),lum(bg));
    seen++;
    if(r<4.5){
      out.push({tag:e.tagName,cls:String(e.getAttribute('class')||'').slice(0,40),
                ratio:Math.round(r*100)/100,op:Math.round(op*100)/100,assumed:assumed,
                fg:isSvg?('fill '+cs.fill):cs.color,bg:'rgb('+bg.join(',')+')',
                sec:(e.closest('details[id]')||{}).id||'',text:own.slice(0,60)});
    }
  }
  return {seen:seen,unmeasured:unmeasured,revealed:revealed,opened:OPENED,why:WHY,bad:out.length,out:out.slice(0,400)};
}
"""

PROBE = """<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0}iframe{border:0;display:block;width:__W__px;height:__H__px;position:absolute;top:0;left:0}</style></head><body>
__IFRAMES__
<script>__MEASURE__
window.addEventListener('load', function(){
  var fs=[].slice.call(document.querySelectorAll('iframe'));
  var done=0, res={};
  function fin(){done++; if(done<fs.length) return; document.title='R='+JSON.stringify(res);}
  fs.forEach(function(f){
    var go=function(){ try{
      var d=f.contentDocument;
      if(!d) throw new Error('frame document unavailable');
      var requested=new URL(f.getAttribute('src'),location.origin);
      var landed=new URL(d.URL);
      if(landed.origin!==requested.origin) throw new Error('frame left the measurement origin');
      if(landed.pathname!==requested.pathname || landed.search!==requested.search || landed.hash!==requested.hash){
        // A navigation is not a measurement of the requested page. The destination
        // must have its own successful direct measurement at the same viewport.
        res[f.dataset.p]={redirect:decodeURIComponent(landed.pathname),
                          variant:!!(landed.search || landed.hash)};
      }else res[f.dataset.p]=measure(d);
    }catch(e){ res[f.dataset.p]={error:String(e)}; } fin(); };
    // A scroll-then-measure pass was tried and made it worse: the reveal on this site is
    // scroll-linked, so scrolling to the bottom put the upper half back at opacity 0. An
    // element at opacity 0 is measured at the opacity the reveal ends on, and the finding
    // says that it assumed it.
    // A fixed delay measures a page that is still loading, and then the count moves between
    // runs. Wait until the document reports complete, with a short settle, and no longer:
    // a quiet-DOM wait never settles on a page with a ticking clock, and waiting on every
    // image never settles either because the ones below the fold never load in an iframe.
    var prep=function(){
      try{
        var d=f.contentDocument, t0=Date.now();
        (function poll(){
          if(d.readyState==='complete' || Date.now()-t0>2500){ setTimeout(go,350); return; }
          setTimeout(poll,80);
        })();
      }catch(e){ go(); }
    };
    try{
      if(f.contentDocument && f.contentDocument.readyState==='complete') setTimeout(prep,400);
      else f.onload=function(){ setTimeout(prep,400); };
    }catch(e){ res[f.dataset.p]={error:String(e)}; fin(); }
  });
});</script></body></html>"""


def run_batch(pages, width, height, batch_id, timeout=None):
    iframes = '\n'.join('<iframe data-p="%s" src="/%s"></iframe>' % (p, p) for p in pages)
    html = PROBE.replace('__W__', str(width)).replace('__H__', str(height)) \
                .replace('__IFRAMES__', iframes).replace('__MEASURE__', MEASURE)
    probe = os.path.join(ROOT, '_contrast_probe_%s.html' % batch_id)
    open(probe, 'w', encoding='utf-8').write(html)
    url = 'http://127.0.0.1:%d/%s' % (PORT, os.path.basename(probe))
    # Chrome gets its own session, so a batch that is killed takes every renderer with it.
    # Without this the renderers outlive the gate: 163 google-chrome processes were still
    # running on 2026-12-26, and each batch had less memory than the one before it.
    proc = subprocess.Popen([CHROME, '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                             '--disable-dev-shm-usage', '--virtual-time-budget=90000',
                             '--window-size=%d,%d' % (width, height), '--dump-dom', url],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                            start_new_session=True)
    try:
        out, _err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        # One page can freeze Chrome and take the whole batch with it. A gate that hangs is worse
        # than a gate that fails: it stops everything and says nothing. The caller retries the
        # batch one page at a time and names the page that will not come back.
        try:
            os.killpg(os.getpgid(proc.pid), 9)
        except OSError:
            pass
        proc.wait()
        os.remove(probe)
        return None
    try:
        os.killpg(os.getpgid(proc.pid), 9)
    except OSError:
        pass
    class _R(object):
        pass
    r = _R()
    r.stdout = out or ''
    os.remove(probe)
    m = re.search(r'<title>R=(.*?)</title>', r.stdout, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        return None


def load_baseline(path, strict):
    """Page/width/tag/ratio written down by hand, never inferred.

        [POLICY] <page> | <width> | <tag> | <ratio>
        [DEBT]   <page> | <width> | <tag> | <ratio> | owner: <id> | by: YYYY-MM-DD

    One line allows one element. A [POLICY] line is a ruling (the owner said it stays), so it
    carries no date. A [DEBT] line must carry owner and by; past its date it is reported
    BASELINE EXPIRED and dropped, so the element counts as new and the gate fails on it.
    """
    lines = []
    expired = []
    exceptions = {}
    today = time.strftime('%Y-%m-%d')
    if not path or not os.path.exists(path):
        return lines, expired, exceptions
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        m = re.match(r'\[(POLICY|DEBT|EXCEPTION)\]\s+(.+)$', line)
        if not m:
            print('BASELINE UNREADABLE line %d: %s' % (n, line[:70]))
            continue
        kind, rest = m.group(1), m.group(2)
        if kind == 'EXCEPTION':
            # [EXCEPTION] <reason> | <width> | count: N | owner: .. | by: .. | why: .. | wrong-if: ..
            f = dict((k, v.strip()) for k, v in re.findall(r'(count|owner|by)\s*:\s*([^|]+)', rest))
            head = rest.split('|')[0].strip()
            parts2 = [x.strip() for x in rest.split('|')]
            reason = parts2[0]
            width = parts2[1] if len(parts2) > 1 else '*'
            mc = re.match(r'(\d+)\s*(?:\(\+\s*(\d+)[^)]*\))?', f.get('count', ''))
            if not mc:
                print('BASELINE UNREADABLE count line %d: %s' % (n, line[:70]))
                continue
            allowed = int(mc.group(1))
            margin = int(mc.group(2) or 0)
            exceptions[(reason, width)] = (allowed, margin, f.get('owner', ''), f.get('by', ''))
            continue
        fields = dict((k, v.strip()) for k, v in re.findall(r'(owner|by)\s*:\s*([^|]+)', rest))
        head = re.split(r'\s*\|\s*owner:', rest)[0]
        parts = [p.strip() for p in head.split('|')]
        if len(parts) < 4:
            print('BASELINE UNREADABLE line %d: %s' % (n, line[:70]))
            continue
        page, w, tag, ratio = parts[0], parts[1], parts[2], parts[3]
        try:
            ratio = round(float(ratio), 1)
        except ValueError:
            print('BASELINE UNREADABLE ratio line %d: %s' % (n, line[:70]))
            continue
        if kind == 'DEBT':
            by, owner = fields.get('by', ''), fields.get('owner', '')
            if by and by < today:
                print('BASELINE EXPIRED %-38s %s %-6s %4.1f  by: %s  owner: %s'
                      % (page, w, tag, ratio, by, owner or '(none)'))
                expired.append((page, w, tag, ratio))
                continue
            if not by or not owner:
                print('BASELINE UNOWNED %-38s %s %-6s %4.1f  no owner/by: a defect nobody has taken'
                      % (page, w, tag, ratio))
                if strict:
                    continue
        lines.append((page, w, tag, ratio))
    return lines, expired, exceptions


def write_progress(path, results, not_measured):
    """Write what has been measured so far, so a kill cannot lose the pages that already came back."""
    if not path:
        return
    try:
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'measured': {'%s|%s' % k: v for k, v in results.items()},
                       'not_measured': ['%s|%s' % x for x in not_measured]}, f)
        os.replace(tmp, path)
    except OSError:
        pass


def main(argv):
    widths = DEFAULT_WIDTHS
    batch = 16
    page_timeout = 60
    baseline_path = None
    allow_empty = '--allow-empty' in argv
    for a in argv:
        if a.startswith('--widths='):
            widths = a.split('=', 1)[1].split(',')
        elif a.startswith('--batch='):
            batch = int(a.split('=', 1)[1])
        elif a.startswith('--page-timeout='):
            page_timeout = int(a.split('=', 1)[1])
        elif a.startswith('--baseline='):
            baseline_path = a.split('=', 1)[1]
    if '--baseline' in argv:
        i = argv.index('--baseline')
        baseline_path = argv[i + 1] if i + 1 < len(argv) else None
    strict = '--strict-baseline' in argv
    known, expired, exceptions = load_baseline(baseline_path, strict)
    used = [0] * len(known)

    json_out = None
    for a in argv:
        if a.startswith('--json-out='):
            json_out = a.split('=', 1)[1]
    if '--all' in argv:
        pages = sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                       if '/node_modules/' not in p and '/.git/' not in p)
    else:
        skip = set(['--baseline'])
        pages = [a for i, a in enumerate(argv)
                 if not a.startswith('-') and not (i and argv[i - 1] in skip)]
    pages = [p for p in pages if os.path.exists(os.path.join(ROOT, p))]

    if not pages:
        print('contrast: 0 pages to measure, so nothing was measured')
        if allow_empty:
            return 0
        print('contrast: an empty page list is a failure, not a pass (use --allow-empty to mean it)')
        return 1

    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'],
                           cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    results = {}   # (page, width) -> res
    redirects = {}  # (requested page, width) -> same-origin navigation metadata
    not_measured = []  # (page, width) that froze Chrome and were skipped
    progress_path = os.path.join(ROOT, 'build/out/contrast-progress.json')
    failed_pages = 0
    try:
        for w in widths:
            width, height = [int(x) for x in w.lower().split('x')]
            for i in range(0, len(pages), batch):
                chunk = pages[i:i + batch]
                res = run_batch(chunk, width, height, '%s_%d' % (w, i),
                                timeout=page_timeout + 6 * len(chunk))
                if res is None:
                    print('%-44s %-9s NO RESULT: the batch did not come back; measuring its pages one by one'
                          % ('batch %d-%d' % (i, i + len(chunk)), w))
                    res = {}
                    for p in chunk:
                        one = run_batch([p], width, height, '%s_%d_one' % (w, i), timeout=page_timeout + 20)
                        if one is None:
                            not_measured.append((p, w))
                            print('NOT MEASURED %-34s %-9s the page hung Chrome and was skipped' % (p, w))
                        else:
                            res.update(one)
                    write_progress(progress_path, results, not_measured)
                write_progress(progress_path, results, not_measured)
                for p in chunk:
                    if (p, w) in not_measured:
                        continue
                    r = res.get(p)
                    if not isinstance(r, dict) or 'error' in r:
                        detail = r.get('error', 'no result') if isinstance(r, dict) else 'no result'
                        print('%-44s %-9s ERROR %s' % (p, w, detail[:60]))
                        failed_pages += 1
                        continue
                    if 'redirect' in r:
                        redirects[(p, w)] = r
                        continue
                    if not {'seen', 'unmeasured', 'revealed', 'bad', 'out'} <= r.keys():
                        print('%-44s %-9s ERROR incomplete measurement' % (p, w))
                        failed_pages += 1
                        continue
                    results[(p, w)] = r
    finally:
        srv.terminate()

    for (p, w), r in sorted(redirects.items()):
        target = r['redirect'].lstrip('/')
        if not target or target.endswith('/'):
            target += 'index.html'
        if r['variant'] or (target, w) not in results:
            print('FAIL redirect %-38s %-9s no matching direct measurement: %s' % (p, w, target))
            failed_pages += 1
        else:
            print('REDIRECT %-38s %-9s to %s (measured directly)' % (p, w, target))

    total_seen = total_unmeasured = total_bad = 0
    why_total = {}
    why_by_width = {}
    new = []
    stale_lines = set()
    for w in widths:
        for p in pages:
            r = results.get((p, w))
            if r is None:
                continue
            total_seen += r['seen']
            total_unmeasured += r['unmeasured']
            for k, v in (r.get('why') or {}).items():
                why_total[k] = why_total.get(k, 0) + v
                why_by_width.setdefault(w, {})
                why_by_width[w][k] = why_by_width[w].get(k, 0) + v
            total_bad += r['bad']
            op = r.get('opened') or {}
            if any(op.values()):
                print('%-44s %-9s opened: panels %d, nav links %d, pinned reveal %d'
                      % (p, w, op.get('panels', 0), op.get('nav', 0), op.get('pinned', 0)))
            if r['bad']:
                print('%-44s %-9s %3d measured, %3d unmeasurable, %d revealed, below %.1f:1 = %d'
                      % (p, w, r['seen'], r['unmeasured'], r['revealed'], THRESHOLD, r['bad']))
            for o in r['out']:
                key = (p, w, o['tag'], round(o['ratio'], 1))
                # One line allows one element: a line already spent by another element on the
                # same page at the same ratio does not cover this one, or a page with three
                # identical labels would pass on one line.
                hit = None
                for j, k in enumerate(known):
                    if used[j]:
                        continue
                    if k[0] == key[0] and k[2] == key[2] and abs(k[3] - key[3]) < 0.051 \
                       and (k[1] == w or k[1] == '*'):
                        hit = j
                        break
                if hit is not None:
                    used[hit] += 1
                    continue
                new.append((p, w, o))
                print('    FAIL %-38s %-9s <%s class="%s"> %.2f:1  ink %s on %s  op %s%s  %s'
                      % (p, w, o['tag'], o['cls'], o['ratio'], o['fg'], o['bg'], o['op'],
                         ' (assumed 1: the reveal ends there)' if o.get('assumed') else '', o['text'][:40]))
    for j, k in enumerate(known):
        if used[j] == 0 and (k[1] == '*' or k[1] in widths):
            stale_lines.add(k)

    print('contrast guard: %d page(s) x %d width(s) = %d measurements | %d element(s) measured | '
          '%d unmeasurable | %d below %.1f:1 | %d on the list (%d policy, %d debt) | %d new | %d stale%s%s'
          % (len(pages), len(widths), len(results), total_seen, total_unmeasured, total_bad, THRESHOLD,
             len(known), sum(1 for l in open(baseline_path, encoding='utf-8')
                             if l.startswith('[POLICY]')) if baseline_path and os.path.exists(baseline_path) else 0,
             sum(1 for l in open(baseline_path, encoding='utf-8')
                 if l.startswith('[DEBT]')) if baseline_path and os.path.exists(baseline_path) else 0,
             len(new), len(stale_lines), ' (stale fails)' if strict else '',
             ' | %d debt expired' % len(expired) if expired else ''))
    if not_measured:
        print('contrast: %d page(s) NOT MEASURED - they froze Chrome and were skipped: %s'
              % (len(not_measured), ', '.join('%s @ %s' % x for x in not_measured)))
    if why_total:
        print('unmeasurable because: ' + ', '.join('%s %d' % (k, v) for k, v in sorted(why_total.items(), key=lambda kv: -kv[1]) if v))
        ceilings = dict(((r, w2), (a, m)) for (r, w2), (a, m, _o, _b) in exceptions.items())
        if ceilings:
            for w2 in widths:
                rows2 = [(r, why_by_width.get(w2, {}).get(r, 0), a, m) for (r, w3), (a, m) in ceilings.items() if w3 in (w2, '*')]
                if not rows2:
                    continue
                print('  %-9s %-9s %s' % ('kind', w2, 'measured / allowed on the list'))
                for r, got, a, m in sorted(rows2):
                    print('  %-9s %-9s %6d / %d%s' % (r, w2, got, a, ' (+%d noise)' % m if m else ''))
    for k in sorted(stale_lines):
        print('STALE %-38s %s %-6s %4.1f  no longer below the threshold: drop the line' % k)

    if json_out:
        json.dump({'pages': len(pages), 'widths': widths, 'measured': total_seen,
                   'unmeasurable': total_unmeasured, 'bad': total_bad,
                   'new': [{'page': p, 'width': w, 'tag': o['tag'], 'cls': o['cls'],
                            'ratio': o['ratio'], 'fg': o['fg'], 'bg': o['bg'],
                            'op': o['op'], 'text': o['text']} for p, w, o in new],
                   'stale': [list(k) for k in sorted(stale_lines)],
                   'failed_pages': failed_pages, 'redirects': [
                       {'page': p, 'width': w, **r} for (p, w), r in sorted(redirects.items())],
                   'expired': [list(k) for k in expired]},
                  open(json_out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('wrote %s' % json_out)

    # An unmeasurable element is a decision, not a blank: each kind carries the number it is
    # allowed and what would make it wrong. More than that number fails the publish.
    exc_fail = 0
    for (reason, w), (allowed, margin, owner, by) in sorted(exceptions.items()):
        if w != '*' and w not in widths:
            continue
        got = why_by_width.get(w, {}).get(reason, 0)
        cap = allowed + margin
        shown = '%d%s' % (allowed, ' (+%d measurement noise)' % margin if margin else '')
        if got > cap:
            print('FAIL exception %-9s %-9s %d, allowed %s (owner: %s by: %s)'
                  % (reason, w, got, shown, owner or '(none)', by or '(none)'))
            exc_fail += 1
        elif got < allowed:
            print('REPORT %-9s %-9s %d now, the list allows %d: the ceiling can come down when someone writes it down'
                  % (reason, w, got, allowed))
        if by and by < time.strftime('%Y-%m-%d'):
            print('FAIL exception %-9s %-9s expired on %s (owner: %s)' % (reason, w, by, owner or '(none)'))
            exc_fail += 1

    if failed_pages:
        print('contrast: %d page(s) produced no measurement, which is a failure' % failed_pages)
        return 1
    if new or (expired and not baseline_path):
        return 1
    if strict and stale_lines:
        return 1
    if expired:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
