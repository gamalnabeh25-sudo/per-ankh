#!/usr/bin/env python3
"""Scroll a sample of pages for real and check that the reveal actually ends at opacity 1.

The contrast gate measures an element at opacity 0 at the 1 the reveal is supposed to end
on, and writes that assumption into every finding it produces. An assumption that is never
checked is a guess. If the reveal does not run, the text is not low-contrast, it is
invisible: a worse fault than anything this gate reports.

So: open the page, scroll it the way a visitor does, wait, then count the text that is
still at opacity 0. Any page with one is a separate, more serious item.

  python3 build/check_reveal.py                    # 12 pages spread over the site
  python3 build/check_reveal.py --pages 30
  python3 build/check_reveal.py kings/001-narmr/index.html index.html

Exit 1 if any sampled page still has text at opacity 0 after the scroll.
"""
import glob, json, os, random, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = 'google-chrome'
PORT = 8777

PROBE = r"""<script>
window.addEventListener('load', function(){
  var H = document.body.scrollHeight, y = 0;
  (function step(){
    y += Math.max(200, Math.round(window.innerHeight * 0.8));
    window.scrollTo(0, y);
    if (y < H) { setTimeout(step, 120); return; }
    setTimeout(function(){
      function opChain(el){
        var op = 1, n = el;
        while (n && n.nodeType === 1) {
          var o = parseFloat(getComputedStyle(n).opacity);
          if (!isNaN(o)) op *= o;
          if (op === 0) return 0;
          n = n.parentElement;
        }
        return op;
      }
      var els = document.querySelectorAll('body *'), stuck = 0, total = 0, sample = '';
      for (var i = 0; i < els.length; i++) {
        var e = els[i];
        if (e.closest('script,style,noscript')) continue;
        var own = '';
        for (var k = 0; k < e.childNodes.length; k++) {
          if (e.childNodes[k].nodeType === 3) own += e.childNodes[k].nodeValue;
        }
        own = own.replace(/\s+/g, ' ').trim();
        if (own.length < 2) continue;
        var cs = getComputedStyle(e);
        if (cs.visibility === 'hidden' || cs.display === 'none') continue;
        total++;
        if (opChain(e) === 0) { stuck++; if (!sample) sample = own.slice(0, 40); }
      }
      document.title = 'R=' + JSON.stringify({total: total, stuck: stuck, sample: sample,
                                               height: H, scrolled: y});
    }, 600);
  })();
});
</script>"""


def sample_pages(n):
    pages = sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                   if '/node_modules/' not in p and '/.git/' not in p)
    if len(pages) <= n:
        return pages
    random.seed(20261216)
    return sorted(random.sample(pages, n))


def check(page, srv_port):
    html = open(os.path.join(ROOT, page), encoding='utf-8', errors='replace').read()
    probe = os.path.join(ROOT, '_reveal_probe.html')
    open(probe, 'w', encoding='utf-8').write(html.replace('</body>', PROBE + '</body>', 1))
    url = 'http://127.0.0.1:%d/_reveal_probe.html' % srv_port
    r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                        '--virtual-time-budget=20000', '--window-size=1440,900', '--dump-dom', url],
                       capture_output=True, text=True)
    os.remove(probe)
    m = re.search(r'<title>R=(.*?)</title>', r.stdout, re.S)
    return json.loads(m.group(1)) if m else None


def main(argv):
    n = 12
    for a in argv:
        if a.startswith('--pages='):
            n = int(a.split('=', 1)[1])
    pages = [a for a in argv if not a.startswith('--')] or sample_pages(n)
    if not pages:
        print('reveal: no pages to sample')
        return 1
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'],
                           cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    stuck_pages = []
    try:
        for p in pages:
            r = check(p, PORT)
            if r is None:
                print('%-46s NO RESULT' % p)
                stuck_pages.append((p, -1))
                continue
            flag = 'STUCK' if r['stuck'] else 'ok'
            print('%-46s %-6s %4d text, %d still at opacity 0 after scrolling %dpx of %d'
                  % (p, flag, r['total'], r['stuck'], r['scrolled'], r['height']))
            if r['stuck']:
                print('    first stuck: %s' % r['sample'])
                stuck_pages.append((p, r['stuck']))
    finally:
        srv.terminate()
    print('reveal: %d page(s) sampled, %d with text still hidden after the scroll'
          % (len(pages), len(stuck_pages)))
    return 1 if stuck_pages else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
