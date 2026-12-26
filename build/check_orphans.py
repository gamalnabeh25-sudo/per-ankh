#!/usr/bin/env python3
"""check_orphans.py - a page nobody links to is a page nobody finds.

Walks every index.html in the tree, reads the <a href> links in each one, and reports any page
that no other page links to. The home page is the root and is exempt. Routes a script builds at
runtime are listed one by one in RUNTIME, with the reason, so a new orphan cannot hide behind them.

Two different defects, both reported:
  ORPHAN   a page on disk that no page links to
  UNSITEMAP a page on disk that the sitemap does not list (a reader who lands on it from Google
            tomorrow will not find it again, and a sitemap rebuild will drop it silently)

Known cases live in build/known_orphans.txt, one per line: path<TAB>reason. A page that stops
being broken is reported too, so the list cannot quietly grow stale.

  python3 build/check_orphans.py
  python3 build/check_orphans.py --baseline build/known_orphans.txt

Exit 0 = every page is linked and listed. Exit 1 = at least one orphan or unlisted page.
"""
import argparse
import glob
import html
import json
import os
import re
import subprocess
import sys
from urllib.parse import urljoin, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HREF = re.compile(r'<a\s[^>]*href="([^"]+)"', re.I)

# Routes a script builds at runtime: the link exists in the page a browser renders, not in the
# bytes. Named one by one, never as a wildcard.
RUNTIME = {
    '/community/article/': 'linked as /community/article/?id=… by a script',
    '/community/discussion/': 'linked as /community/discussion/?id=… by a script',
}


def pages():
    out = {}
    for p in glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith(('node_modules', '.git', '_shots')):
            continue
        url = '/' + rel[:-len('index.html')]
        out[url] = p
    return out


def is_redirect_stub(path):
    """A redirect stub is unlinked and unlisted on purpose: it carries a meta refresh to the page
    that replaced it and asks not to be indexed. That is a correct page, not an orphan."""
    html = open(path, encoding='utf-8', errors='replace').read()
    return ('http-equiv="refresh"' in html.lower() or 'http-equiv=refresh' in html.lower()) \
        and 'noindex' in html.lower()


RENDER_PROBE = '''<!doctype html><meta charset="utf-8"><title>Orphan link probe</title>
<body><pre id="result"></pre><script>
const sources = __SOURCES__;
const candidates = new Set(__CANDIDATES__);
const width = 1440, height = 900;
const production = 'https://per-ankh-egypt.vercel.app';
function pathOf(url) {
  let p = url.pathname.replace(/\\/index\\.html$/, '/');
  if (!p.endsWith('/')) p += '/';
  return p;
}
function read(source) {
  return new Promise(resolve => {
    const f = document.createElement('iframe');
    f.width = width; f.height = height;
    f.style = 'position:absolute;left:0;top:0;border:0';
    let finished = false, settle = null, poll = null;
    // 9s was tight enough that a loaded machine timed out on four paths that a retry
    // then read fine: a gate that fails at random on a healthy tree teaches people
    // to ignore it. Longer first wait, and the runner retries a timed-out path once.
    const deadline = setTimeout(() => done({error:'load timed out before DOM became readable'}), 20000);
    function done(r) {
      if (finished) return;
      finished = true;
      clearTimeout(deadline); clearTimeout(settle); clearInterval(poll);
      f.remove(); resolve(r);
    }
    function schedule() {
      const d = f.contentDocument;
      if (!d || d.URL === 'about:blank' || d.readyState === 'loading' || settle) return;
      settle = setTimeout(() => {
        try {
          const d = f.contentDocument;
          if (!d || d.URL === 'about:blank' || d.readyState === 'loading') {
            settle = null; return;
          }
          const final = new URL(d.URL);
          if (final.origin !== location.origin) return done({error:'navigation left the test site'});
          const landed = pathOf(final);
          if (landed !== source || final.search || final.hash) {
            return done({redirect:landed, variant:!!(final.search || final.hash)});
          }
          const inbound = new Set(), resources = new Set();
          let href = 0, src = 0, internalAnchors = 0;
          for (const el of d.querySelectorAll('[href],[src]')) {
            for (const attr of ['href','src']) {
              if (!el.hasAttribute(attr)) continue;
              if (attr === 'href') href++; else src++;
              const value = el.getAttribute(attr);
              if (!value || !value.trim()) continue;
              let target;
              try { target = new URL(value, d.baseURI); } catch { continue; }
              if (target.origin !== location.origin && target.origin !== production) continue;
              const page = pathOf(target);
              const anchor = attr === 'href' && ['a','area'].includes(el.localName);
              if (anchor) internalAnchors++;
              if (page === source || !candidates.has(page)) continue;
              // Resource references are inspected and reported, but are not inbound
              // navigation. An image or preload does not make a page discoverable.
              if (anchor) inbound.add(page); else resources.add(page);
            }
          }
          done({href, src, internalAnchors, inbound:[...inbound], resources:[...resources]});
        } catch (e) { done({error:String(e)}); }
      }, 1100);
    }
    f.addEventListener('load', schedule);
    poll = setInterval(schedule, 70);
    f.src = source; document.body.append(f);
  });
}
(async () => {
  const results = [];
  for (let i = 0; i < sources.length; i += 10) {
    const group = sources.slice(i,i+10);
    const measures = await Promise.all(group.map(read));
    for (let j = 0; j < group.length; j++) {
      let m = measures[j];
      // One retry for a path the browser starved: a timeout says nothing about the page.
      if (m && m.error) m = await read(group[j]);
      results.push([group[j], m]);
    }
  }
  document.getElementById('result').textContent = JSON.stringify(results);
  document.title = 'Orphan link probe complete';
})();
</script></body>'''


def read_render_batch(port, address):
    return subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox',
                           '--disable-dev-shm-usage', '--mute-audio',
                           '--virtual-time-budget=100000', '--dump-dom', address.format(port),
                           '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost'],
                          capture_output=True, text=True, timeout=95)


def inbound_rendered(all_pages, candidates):
    """Read actual attributes after JavaScript, once per source. Never filter by slug text."""
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from functools import partial
    from threading import Thread

    payloads = {}
    source_paths = sorted(all_pages)
    batches = [source_paths[i:i+75] for i in range(0, len(source_paths), 75)]
    for i, batch in enumerate(batches):
        payloads['/__orphan_probe_%d.html' % i] = RENDER_PROBE.replace(
            '__SOURCES__', json.dumps(batch).replace('<', '\\u003c')).replace(
            '__CANDIDATES__', json.dumps(sorted(candidates)).replace('<', '\\u003c')).encode()

    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            if self.path not in payloads:
                return super().do_GET()
            data = payloads[self.path]
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    results = {}
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=ROOT)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for i, batch in enumerate(batches):
                r = read_render_batch(server.server_port, 'http://127.0.0.1:{}/__orphan_probe_' + str(i) + '.html')
                match = re.search(r'<pre id="result">(.*?)</pre>', r.stdout, re.S)
                if r.returncode or not match:
                    raise RuntimeError('render batch %d did not return a document (Chrome rc=%d)' % (i, r.returncode))
                rows = json.loads(html.unescape(match[1]))
                if [url for url, _ in rows] != batch:
                    raise RuntimeError('render batch %d returned incomplete or unexpected coverage' % i)
                results.update(rows)
                print('orphans render: %d/%d paths returned' % (len(results), len(all_pages)), flush=True)
        finally:
            server.shutdown()
            thread.join()

    found = {c: set() for c in candidates}
    resource_refs = {c: set() for c in candidates}
    redirects = {}
    href = src = internal_anchors = direct = pages_with_attrs = 0
    errors = [(u, v['error']) for u, v in results.items() if 'error' in v]
    if errors:
        raise RuntimeError('%d failed paths: %s' % (len(errors), '; '.join('%s: %s' % item for item in errors[:8])))
    for url, result in results.items():
        if 'redirect' in result:
            redirects[url] = result
            continue
        direct += 1
        href += result['href']; src += result['src']; internal_anchors += result['internalAnchors']
        pages_with_attrs += bool(result['href'] or result['src'])
        for dest in result['inbound']:
            found[dest].add(url)
        for dest in result['resources']:
            resource_refs[dest].add(url)
    for url, result in redirects.items():
        target = result['redirect']
        landed = results.get(target, {})
        if result['variant'] or 'href' not in landed:
            raise RuntimeError('%s redirects to %s, without a direct measurement of the same destination' % (url, target))
        print('orphans render REDIRECT %s -> %s (destination checked directly)' % (url, target))
    print('orphans render coverage: %d requested | %d direct | %d redirect | %d pages with attributes | '
          '%d href | %d src | %d internal anchor href' %
          (len(all_pages), direct, len(redirects), pages_with_attrs, href, src, internal_anchors))
    for dest, callers in resource_refs.items():
        if callers:
            print('orphans render RESOURCE ONLY %s from %d page(s); not an inbound link' % (dest, len(callers)))
    return found

def inbound(all_pages):
    links = {u: set() for u in all_pages}
    for url, path in all_pages.items():
        html = open(path, encoding='utf-8', errors='replace').read()
        for h in set(HREF.findall(html)):
            if h.startswith(('http', 'mailto:', 'javascript:', 'tel:', 'data:')):
                continue
            tgt = urlparse(urljoin(url, h)).path
            if not tgt.endswith('/'):
                tgt += '/'
            if tgt in links and tgt != url:
                links[tgt].add(url)
    return links


def sitemap_urls():
    path = os.path.join(ROOT, 'sitemap.xml')
    if not os.path.exists(path):
        return None
    return set(re.findall(r'<loc>([^<]+)</loc>', open(path, encoding='utf-8').read()))


def load_baseline(path):
    known = {}
    if not path or not os.path.exists(path):
        return known
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) >= 2:
            known[parts[0]] = parts[1]
    return known


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baseline', default='build/known_orphans.txt')
    ap.add_argument('--render', action='store_true', help='read the DOM after JavaScript, not the bytes')
    a = ap.parse_args()
    known = load_baseline(os.path.join(ROOT, a.baseline) if not os.path.isabs(a.baseline) else a.baseline)

    all_pages = pages()
    links = inbound(all_pages)
    site = sitemap_urls()
    base = 'https://per-ankh-egypt.vercel.app'

    orphans, unlisted = [], []
    for url in sorted(all_pages):
        if url == '/':
            continue
        if is_redirect_stub(all_pages[url]):
            continue
        if not links[url] and url not in RUNTIME:
            orphans.append(url)
        if site is not None and (base + url) not in site:
            unlisted.append(url)

    if a.render:
        try:
            rendered = inbound_rendered(all_pages, orphans)
        except (RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError, OSError) as exc:
            print('FAIL   orphan browser measurement incomplete: %s' % exc)
            return 1
        still = []
        for url in orphans:
            if rendered.get(url):
                print('LINKED-BY-SCRIPT %-44s linked from %s' % (url, ', '.join(sorted(rendered[url])[:3])))
            else:
                still.append(url)
        orphans = still

    bad = 0
    for url in orphans:
        if url in known:
            print('KNOWN  orphan %-52s %s' % (url, known[url]))
        else:
            print('FAIL   orphan %-52s no page links here' % url)
            bad += 1
    for url in unlisted:
        if url in known:
            print('KNOWN  unsitemap %-49s %s' % (url, known[url]))
        else:
            print('FAIL   unsitemap %-49s not in sitemap.xml' % url)
            bad += 1
    for url in known:
        if url not in orphans and url not in unlisted:
            print('STALE  %-52s in the baseline but no longer broken' % url)
    print('%d pages, %d orphan(s), %d missing from the sitemap, %d problem(s), %d baselined'
          % (len(all_pages), len(orphans), len(unlisted), bad, len(known)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
