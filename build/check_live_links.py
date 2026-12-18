#!/usr/bin/env python3
"""Weigh the live site's links and assets, not the tree's.

The tree guards (check_internal_links.py, check-page-links.py) read files. A file
that is in the tree can still be missing from what the site serves: a derivative
named in a srcset before it was uploaded answers 404 in production while the tree
is perfect. That is the defect this job exists for. It is exactly how the 640w
banner step would fail if the images and the markup landed in different commits,
and it is invisible to every guard that opens a file.

What fails the job:
  - a page in sitemap.xml that does not answer 200
  - an internal link or asset on a page that does not answer 200
  - an asset that answers 200 with HTML, which is a soft 404 wearing a 200
What does not fail the job:
  - an external link that is down. Government sites go down for maintenance and
    the job would cry wolf every week; external results are printed and counted
    separately, and the count is the signal.

Usage:
  python3 build/check_live_links.py
  python3 build/check_live_links.py --base http://127.0.0.1:8799 --external no
"""
import argparse
import collections
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA_BROWSER = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
              'Chrome/131.0.0.0 Safari/537.36')
UA_BOT = 'per-ankh-link-check/1 (+https://per-ankh-egypt.vercel.app/)'
UA = UA_BROWSER
ATTR = re.compile(r'(?<![\w-])(href|src)\s*=\s*"([^"]*)"', re.I)
SRCSET = re.compile(r'srcset\s*=\s*"([^"]*)"', re.I)
LOC = re.compile(r'<loc>\s*([^<\s]+)\s*</loc>', re.I)
NON_MARKUP = re.compile(r'(?is)<(script|style)\b.*?</\1>')
ASSET_EXT = {'.webp', '.jpg', '.jpeg', '.png', '.gif', '.svg', '.avif', '.ico',
             '.css', '.js', '.mjs', '.woff2', '.woff', '.ttf', '.mp3', '.m4a',
             '.mp4', '.webm', '.json', '.xml', '.txt'}
SKIP_SCHEME = ('mailto:', 'tel:', 'javascript:', 'data:', 'whatsapp:', 'sms:')


def get(url, timeout, head=False, ua=None):
    """Return (status, content_type, body_or_None). Never raises for HTTP errors."""
    req = urllib.request.Request(url, method='HEAD' if head else 'GET',
headers={'User-Agent': ua or UA,
                                         'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                                         'Accept-Language': 'ar,en;q=0.8'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ctype = r.headers.get('content-type', '')
            body = None if head else r.read(400000)
            return r.status, ctype, body
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('content-type', ''), None
    except Exception as e:                                  # timeouts, DNS, TLS
        return 0, 'error: %s' % type(e).__name__, None


def status_only(url, timeout, ua=None):
    """HEAD, and fall back to a one-byte GET where HEAD is refused."""
    st, ct, _ = get(url, timeout, head=True, ua=ua)
    if st in (403, 405, 501) or st == 0:
        st, ct, _ = get(url, timeout, ua=ua)
    return st, ct


OK = (200, 203, 204, 206)

def two_looks(url, timeout, pause):
    """Ask a site twice before calling its page dead.

    A 404 on the first look is not evidence of anything. One link in this site's
    sources answered 404 to a checker and 200 in a browser on the same day: the
    site redirects to a language path, and a request that does not look like a
    browser can land on a 404 the reader never sees. So the first look is a
    browser user-agent, the second, after a pause, is the plain one, and a page
    is only a candidate when both say 404 or 410.
    """
    first = status_only(url, timeout, ua=UA_BROWSER)
    if first[0] in OK or first[0] in (301, 302, 303, 307, 308):
        return first, first
    if first[0] in (404, 410):     # the one verdict worth a pause and a second look
        time.sleep(pause)
    second = status_only(url, timeout, ua=UA_BOT)
    return first, second


def ext_of(path):
    p = path.rsplit('/', 1)[-1]
    return ('.' + p.rsplit('.', 1)[-1].lower()) if '.' in p else ''


def refs(html):
    """Every href/src and every srcset candidate in a page, script bodies excluded."""
    html = NON_MARKUP.sub('', html)
    out = [(m.group(1).lower(), m.group(2).strip()) for m in ATTR.finditer(html)]
    for m in SRCSET.finditer(html):
        for part in m.group(1).split(','):
            cand = part.strip().split(' ')[0].strip()
            if cand:
                out.append(('srcset', cand))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://per-ankh-egypt.vercel.app')
    ap.add_argument('--sitemap', help='default <base>/sitemap.xml')
    ap.add_argument('--timeout', type=int, default=20)
    ap.add_argument('--concurrency', type=int, default=16)
    ap.add_argument('--external', default='yes', choices=['yes', 'no'])
    ap.add_argument('--pause', type=float, default=1.5,
                    help='seconds between the two looks at an external link')
    ap.add_argument('--limit', type=int, help='check only the first N sitemap pages')
    a = ap.parse_args()

    base = a.base.rstrip('/')
    host = urllib.parse.urlsplit(base).netloc
    sitemap = a.sitemap or base + '/sitemap.xml'

    st, ct, body = get(sitemap, a.timeout)
    if st != 200 or not body:
        print('sitemap: %s answered %s, cannot enumerate the site' % (sitemap, st))
        return 1
    pages = [u for u in LOC.findall(body.decode('utf-8', 'replace')) if u.startswith(base)]
    if a.limit:
        pages = pages[:a.limit]
    if base not in pages:
        pages.append(base + '/')
    print('live links: base %s, %d page(s) in the sitemap, checked %s'
          % (base, len(pages), time.strftime('%Y-%m-%d')))

    broken_pages, internal, external = [], set(), set()
    with ThreadPoolExecutor(a.concurrency) as pool:
        htmls = list(pool.map(lambda u: (u, get(u, a.timeout)), pages))

    for url, (st, ct, body) in htmls:
        if st != 200 or not body:
            broken_pages.append((url, st))
            continue
        for kind, ref in refs(body.decode('utf-8', 'replace')):
            if not ref or ref.startswith('#') or ref.lower().startswith(SKIP_SCHEME):
                continue
            absolute = urllib.parse.urljoin(url, ref).split('#')[0]
            parts = urllib.parse.urlsplit(absolute)
            if parts.netloc == host:
                internal.add(absolute)
            elif parts.scheme in ('http', 'https'):
                external.add(absolute)

    print('  %d page(s) read, %d internal target(s), %d external' % (len(pages), len(internal), len(external)))
    pages_checked = set(pages)
    missing, soft = [], []
    todo = sorted(internal - pages_checked)
    with ThreadPoolExecutor(a.concurrency) as pool:
        results = list(pool.map(lambda u: (u, status_only(u, a.timeout)), todo))
    for url, (st, ct) in results:
        if st != 200:
            missing.append((url, st))
        elif ext_of(urllib.parse.urlsplit(url).path) not in ('', '.html', '.htm') \
                and 'html' in ct.lower():
            soft.append((url, ct))

    down = []
    recovered = []
    if a.external == 'yes' and external:
        with ThreadPoolExecutor(max(2, a.concurrency)) as pool:
            ext_res = list(pool.map(lambda u: (u, two_looks(u, a.timeout, a.pause)),
                                    sorted(external)))
        for url, (first, second) in ext_res:
            if first[0] in OK or second[0] in OK or second[0] in (301, 302, 303, 307, 308):
                if first[0] in (404, 410):
                    recovered.append((url, first[0], second[0]))
                continue
            down.append((url, first[0], second[0]))

    for label, rows in (('page in the sitemap did not answer 200', broken_pages),
                        ('internal link or asset missing', missing),
                        ('asset answered 200 with HTML (soft 404)', soft)):
        if rows:
            print('  %s: %d' % (label, len(rows)))
            for url, why in rows[:40]:
                print('    %s  <- %s' % (why, url))
            if len(rows) > 40:
                print('    ... and %d more' % (len(rows) - 40))
    asked = len(external)
    print('  external links, two looks each: %d checked, %d answered only on the second look, '
          '%d still not answering (not fatal: a government site being down is not this repo\'s bug)'
          % (asked, len(recovered), len(down)))

    def klass(first, second):
        # A candidate needs BOTH looks to say 404 or 410. One look saying 403 is a
        # bot wall, not a dead page: a site that answers a browser user-agent with
        # 403 and a plain one with 404 is telling the checker nothing about the
        # page a reader would see.
        if first in (404, 410) and second in (404, 410):
            return 'candidate dead (404/410 on both looks)'
        if 401 in (first, second) or 403 in (first, second) or 429 in (first, second):
            return 'blocked by a bot wall'
        if first == 0 or second == 0:
            return 'unreachable (timeout, DNS or a TLS reset)'
        if max(first, second) >= 500:
            return 'server error'
        return 'other %d/%d' % (first, second)
    for name, n in collections.Counter(klass(f, s2) for _u, f, s2 in down).most_common():
        print('    %-44s %d' % (name, n))
    for url, a1, a2 in recovered:
        print('    recovered on the second look: %s -> %s  %s' % (a1, a2, url))
    cand = [(u, f, s2) for u, f, s2 in down if f in (404, 410) and s2 in (404, 410)]
    if cand:
        print('    candidates, not verdicts. Check one in a browser before anyone edits a '
              'citation: a checker with no JavaScript and no session can be wrong.')
        for url, _f, _s in cand[:40]:
            print('      %s' % url)

    fatal = len(broken_pages) + len(missing) + len(soft)
    print('live links: %d page(s), %d internal target(s), %d external, %d fatal'
          % (len(pages), len(internal), len(external), fatal))
    return 1 if fatal else 0


if __name__ == '__main__':
    sys.exit(main())
