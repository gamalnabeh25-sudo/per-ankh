#!/usr/bin/env python3
"""Refuse a page whose number range the reader meets backwards.

A range is read in the order the reader meets it, and an Arabic page is read right to
left, so the first number in DOM order must be the one on the right. That is not the
same as "the smaller number", because a BCE range is written larger first
(«٢٥٨٩–٢٥٦٦ ق.م»), and it is not a property of the digits: the rule is DOM order.

Two passes, cheap first:

  static    no range may be wrapped in a `<span dir="ltr">` on a page or in the data.
            A wrap pins the run to the element's direction and puts the first number on
            the left. This is a text scan, so it costs milliseconds.
  measure   load every page that carries a range, at 390 and 1440, and compare the x
            positions of the first and second number with the Range API. A range inside
            an explicit LTR container (an English reference line, `<bdi dir="ltr">`) is
            exempt: the container states its own direction, so left-to-right is correct
            there. That is a rule about containers, not a list of pages.

Both are fail-closed: a missing browser or a page that will not load is a failure, not a
skip. Nothing here belongs in build/known-gate-debt: a wrapped range and a backwards
range are both defects the reader can see.

  python3 build/check_range_order.py              # both passes
  python3 build/check_range_order.py --static     # the text scan only
  python3 build/check_range_order.py --jobs 6 --limit 20   # measure a sample
"""
import argparse
import glob
import html as H
import json
import os
import re
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get('CHROME_BIN', 'google-chrome')
# One page load may not outlive this. Chrome runs in its own session so the whole process
# group can be killed after every load: a headless run that hangs, or one that exits and
# leaves its zygote and crashpad children behind, otherwise piles up thousands of
# processes and starves the machine for every later gate.
PAGE_TIMEOUT = int(os.environ.get('PA_PAGE_TIMEOUT', '45'))

# A wrap this tool could have written, on a page or in the escaped form the data carries.
WRAP = re.compile(r'<span dir="ltr"(?: style="unicode-bidi:isolate-override")?>([^<]*)</span>')
WRAP_JSON = re.compile(r'<span dir=\\"ltr\\"(?: style=\\"unicode-bidi:isolate-override\\")?>([^<]*)</span>')
RANGE_ANY = re.compile(r'^[\d\u0660-\u0669]{1,4}(?:\s*[–—-]\s*[\d\u0660-\u0669]{1,4})+$')

JS = """
window.addEventListener('load', function(){ setTimeout(function(){
  document.querySelectorAll('details').forEach(function(d){d.open=true});
  var R=/([0-9\\u0660-\\u0669]{1,4})\\s?[-\\u2013]\\s?([0-9\\u0660-\\u0669]{1,4})/g;
  function strong(ch){ if(/[A-Za-z]/.test(ch)) return 'ltr'; if(/[\\u0600-\\u06FF]/.test(ch)) return 'rtl'; return null; }
  // W2 of the Unicode bidi algorithm: the first strong character before a European number
  // decides what that number is. The browser reports the facts and Python decides the
  // expectation (expect_dir below), so the rule has one home and a selftest can reach it.
  function facts(t,i){
    var L=null,k,s;
    for(k=i-1;k>=Math.max(0,i-40);k--){ s=strong(t[k]); if(s){L=s;break;} }
    // A page marker before the range means an Arabic citation, whatever word precedes it.
    // The list is the word shapes themselves, not a character count: «الصفحة» is seven
    // characters with the space, and a fixed window would miss it and pass the range as a
    // Latin citation. Longer shapes first so «صص» is not read as «ص».
    var near=t.slice(Math.max(0,i-14),i);
    var marker=/(?:^|[^\u0600-\u06FF])(?:الصفحات|صفحات|الصفحة|صفحة|صص|ص)\s*$/.test(near);
    return {L:L, marker:marker};
  }
  var out=[], w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT), n;
  while((n=w.nextNode()) && out.length<12){
    var pe=n.parentElement;
    if(pe.closest('script,style,noscript')) continue;
    var exempt=!!pe.closest('[dir="ltr"], bdi[dir="ltr"]');
    var t=n.textContent, m, re=new RegExp(R.source,'g');
    while((m=re.exec(t)) && out.length<12){
      var dash=m[0].search(/[-\\u2013]/);
      var a=document.createRange(); a.setStart(n,m.index); a.setEnd(n,m.index+dash);
      var b=document.createRange(); b.setStart(n,m.index+dash+1); b.setEnd(n,m.index+m[0].length);
      var ra=a.getBoundingClientRect(), rb=b.getBoundingClientRect();
      if(!ra.width && !rb.width) continue;
      var f=facts(t,m.index), digits=/[\u0660-\u0669]/.test(m[0])?'arab':'lat';
      var sep=m[0].indexOf('-')>=0?'hyphen':'dash';
      out.push({t:m[0], exempt:exempt, L:f.L, marker:f.marker, digits:digits, sep:sep, before:t.slice(Math.max(0,m.index-40),m.index), after:t.slice(m.index+m[0].length,m.index+m[0].length+40), aL:+ra.left.toFixed(1), bL:+rb.left.toFixed(1), aT:+ra.top.toFixed(1), bT:+rb.top.toFixed(1)});
    }
  }
  var pre=document.createElement('pre'); pre.id='pa-res'; pre.textContent=JSON.stringify(out);
  document.body.appendChild(pre);
},1400); });
"""


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def data_files():
    return sorted(glob.glob(os.path.join(ROOT, 'data', '**', '*.json'), recursive=True))


def rel(p):
    return os.path.relpath(p, ROOT)


def static_scan():
    """Every wrap that holds a number range, on pages and in the data."""
    hits = []
    for p in pages():
        s = open(p, encoding='utf-8', errors='replace').read()
        for m in WRAP.finditer(s):
            if RANGE_ANY.match(m.group(1).strip()):
                hits.append((rel(p), m.group(1).strip()))
    for p in data_files():
        s = open(p, encoding='utf-8', errors='replace').read()
        for m in WRAP_JSON.finditer(s):
            if RANGE_ANY.match(m.group(1).strip()):
                hits.append((rel(p), m.group(1).strip()))
    return hits


def injected(path):
    h = open(path, encoding='utf-8', errors='replace').read()
    i = h.rfind('</body>')
    if i < 0:
        return (h + '<script>' + JS + '</script>').encode()
    return (h[:i] + '<script>' + JS + '</script>' + h[i:]).encode()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        u = self.path.split('?')[0]
        p = os.path.join(ROOT, u.lstrip('/'))
        if u.endswith('/'):
            p = os.path.join(p, 'index.html')
        if u in SERVED and os.path.isfile(p):
            b = CACHE.get(u) or injected(p)
            CACHE[u] = b
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        return super().do_GET()


SERVED = set()
CACHE = {}


def measure_one(port, url, width):
    p = subprocess.Popen(
        [CHROME, '--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
         '--mute-audio', '--hide-scrollbars', '--window-size=%d,900' % width,
         '--virtual-time-budget=20000', '--dump-dom',
         'http://127.0.0.1:%d%s' % (port, url),
         '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, _err = p.communicate(timeout=PAGE_TIMEOUT)
    except subprocess.TimeoutExpired:
        out = ''
    finally:
        # Take the whole session down: the browser and every child it spawned.
        try:
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
        except Exception:
            pass
        try:
            p.communicate(timeout=10)
        except Exception:
            pass
    m = re.search(r'<pre id="pa-res">(.*?)</pre>', out, re.S)
    if not m:
        return None
    return json.loads(H.unescape(m.group(1)))


SELFTEST = [
    # (L, marker, digits, sep, expected). L is the nearest strong character before the
    # range: 'rtl' Arabic, 'ltr' Latin, None when the range starts its own text run.
    # sep is the character between the numbers: 'hyphen' is U+002D, 'dash' is U+2013.
    (None, False, 'lat', 'hyphen', 'ltr'),   # dynasties/03 phone SVG, starts with «31-32»
    (None, False, 'lat', 'dash', 'rtl'),     # «3100–30 قبل الميلاد» in the same page
    ('rtl', False, 'lat', 'hyphen', 'rtl'),  # «ص 31-32»: an Arabic character before it
    ('ltr', False, 'lat', 'hyphen', 'ltr'),  # «pp. 27-28» inside a Latin citation
    ('rtl', False, 'arab', 'dash', 'rtl'),   # «ص ٣١–٣٢»: Arabic-Indic digits anyway
    (None, True, 'lat', 'hyphen', 'rtl'),    # a page marker with nothing else before it
]


def expect_dir(row):
    """Which number the reader reaches first, from the facts the page reports.

    W2 of the Unicode bidi algorithm: the first strong character before a European number
    decides what that number is. An Arabic character (AL) turns it into an Arabic number,
    and the RTL line lays it out right to left, so the first number sits on the right. With
    no strong character before it the number stays European (EN) and the range is an LTR
    block of its own, so the first number sits on the left. Arabic-Indic digits are Arabic
    numbers (AN) whatever precedes them and always read right to left.
    """
    if row.get('digits') == 'arab' or row.get('marker') or row.get('L') == 'rtl':
        return 'rtl'
    if row.get('L') == 'ltr':
        return 'ltr'
    # No strong character before the range. U+002D is a European separator (ES), and W4
    # turns EN ES EN into one European number, so the range is a single LTR block and the
    # first number sits on the left. U+2013 is a neutral (ON): it does not merge them, the
    # two numbers stay separate runs, and the neutral takes the paragraph direction, so in
    # Arabic text the first number sits on the right. Measured on dynasties/03 at 390 and
    # 1440: «31-32» first number 346.0 against 377.4, «3100–30» 89.0 against 70.4.
    return 'ltr' if row.get('sep') == 'hyphen' else 'rtl'


def selftest():
    bad = 0
    for L, marker, digits, sep, want in SELFTEST:
        got = expect_dir({'L': L, 'marker': marker, 'digits': digits, 'sep': sep})
        if got != want:
            bad += 1
            print('  SELFTEST FAIL L=%r marker=%r digits=%r sep=%r got %s want %s'
                  % (L, marker, digits, sep, got, want))
    print('selftest: %d/%d cases pass' % (len(SELFTEST) - bad, len(SELFTEST)))
    return 1 if bad else 0


def main(argv):
    if '--selftest' in argv:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--static', action='store_true', help='text scan only')
    ap.add_argument('--measure', action='store_true', help='browser pass only')
    ap.add_argument('--jobs', type=int, default=1, help='concurrent browser loads (default 1)')
    ap.add_argument('--deadline', type=int, default=0,
                    help='stop measuring after N seconds; unmeasured pages are reported and fail')
    ap.add_argument('--limit', type=int, default=0, help='measure at most N pages')
    ap.add_argument('--skip', type=int, default=0, help='skip the first N pages (chunking)')
    ap.add_argument('--widths', default='390,1440')
    args = ap.parse_args(argv)

    bad = 0
    if not args.measure:
        hits = static_scan()
        files = len(set(h[0] for h in hits))
        print('STATIC: %d wrapped range(s) across %d file(s)' % (len(hits), files))
        for h in hits[:10]:
            print('  FAIL %s holds a wrapped range: %s' % h)
        bad += len(hits)
        if hits or args.static:
            return 1 if bad else 0

    # Which pages carry a range at all: a page with none costs a browser load for nothing.
    carry = []
    for p in pages():
        s = open(p, encoding='utf-8', errors='replace').read()
        s = re.sub(r'<script.*?</script>', '', s, flags=re.S)
        s = re.sub(r'<style.*?</style>', '', s, flags=re.S)
        s = re.sub(r'<[^>]+>', '', s)
        if re.search(r'[0-9\u0660-\u0669]{1,4}\s?[–—-]\s?[0-9\u0660-\u0669]{1,4}', s):
            carry.append(p)
    if args.skip:
        carry = carry[args.skip:]
    if args.limit:
        carry = carry[:args.limit]
    if not carry:
        print('ORDER: no page carries a number range')
        return 1 if bad else 0

    for p in carry:
        SERVED.add('/' + rel(p)[:-len('index.html')])

    widths = [int(w) for w in args.widths.split(',')]
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=ROOT)) as srv:
        port = srv.server_port
        th = Thread(target=srv.serve_forever, daemon=True)
        th.start()
        jobs = [(p, w) for p in carry for w in widths]
        results = []
        skipped = []
        end = (time.time() + args.deadline) if args.deadline else None
        try:
            with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
                futs = {pool.submit(measure_one, port, '/' + rel(p)[:-len('index.html')], w): (p, w)
                        for p, w in jobs}
                for f, (p, w) in futs.items():
                    if end is None:
                        results.append((p, w, f.result()))
                        continue
                    left = end - time.time()
                    if left <= 0:
                        f.cancel()
                        skipped.append((rel(p), w))
                        continue
                    try:
                        results.append((p, w, f.result(timeout=left)))
                    except FuturesTimeout:
                        f.cancel()
                        skipped.append((rel(p), w))
        finally:
            srv.shutdown()
            th.join()

    total = measured = exempt = backwards = 0
    ltr_cases = []
    unloadable = []
    for p, w, rows in results:
        if rows is None:
            unloadable.append((rel(p), w))
            continue
        for row in rows:
            total += 1
            if row['exempt']:
                exempt += 1
                print('  EXEMPT %s at %d: «%s»  [before] %s  [after] %s'
                      % (rel(p), w, row['t'], row.get('before','')[-40:], row.get('after','')[:40]))
                continue
            measured += 1
            row['expect'] = expect_dir(row)
            # Right is larger x, so the first number is in the reader's path only when its
            # left edge is to the right of the second number's. A range can break across a
            # line, and then the line decides: the first number must be on the earlier line.
            if abs(row['aT'] - row['bT']) > 2:
                backwards_here = row['aT'] > row['bT']
            elif row.get('expect') == 'ltr':
                ltr_cases.append((rel(p), w, row['t'], row.get('before','')[-40:], row.get('after','')[:40]))
                # The range sits in a Latin run inside an Arabic paragraph («pp. 27-28» in an
                # English citation). The bidi algorithm lays that run left to right, so the
                # first number belongs on the left and the rule inverts with the context.
                backwards_here = row['aL'] > row['bL']
            else:
                backwards_here = row['aL'] < row['bL']
            if backwards_here:
                backwards += 1
                if backwards <= 10:
                    print('  ORDER %s at %d: «%s» first number at %.1f, second at %.1f'
                          % (rel(p), w, row['t'], row['aL'], row['bL']))
    for c in ltr_cases[:20]:
        print('  LTR-CONTEXT %s at %d: «%s»  [before] %s  [after] %s' % c)
    print('ORDER: %d range reading(s) over %d page(s) at %s · %d measured · %d in explicit LTR '
          'containers (exempt) · %d read left-to-right inside a Latin citation · %d backwards'
          % (total, len(carry), args.widths, measured, exempt, len(ltr_cases), backwards))
    for u in unloadable[:5]:
        print('  FAIL page did not load: %s at %d' % u)
    if unloadable:
        print('ORDER: %d page/width combination(s) did not load' % len(unloadable))
    if skipped:
        print('ORDER: %d page/width combination(s) not measured inside the %ds deadline'
              % (len(skipped), args.deadline))
    print('MEASURED: %d of %d page(s) at %s · %d page(s) skipped · static %d wrapped range(s)'
          % (len(set(p for p, w, rows in results if rows is not None)), len(carry), args.widths,
             len(set(p for p, w in skipped)), bad))
    return 1 if (bad or backwards or unloadable or skipped) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
