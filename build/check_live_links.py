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

UA = 'per-ankh-link-check/1 (+https://per-ankh-egypt.vercel.app/)'
ATTR = re.compile(r'(?<![\w-])(href|src)\s*=\s*"([^"]*)"', re.I)
SRCSET = re.compile(r'srcset\s*=\s*"([^"]*)"', re.I)
LOC = re.compile(r'<loc>\s*([^<\s]+)\s*</loc>', re.I)
NON_MARKUP = re.compile(r'(?is)<(script|style)\b.*?</\1>')
ASSET_EXT = {'.webp', '.jpg', '.jpeg', '.png', '.gif', '.svg', '.avif', '.ico',
             '.css', '.js', '.mjs', '.woff2', '.woff', '.ttf', '.mp3', '.m4a',
             '.mp4', '.webm', '.json', '.xml', '.txt'}
SKIP_SCHEME = ('mailto:', 'tel:', 'javascript:', 'data:', 'whatsapp:', 'sms:')


def get(url, timeout, head=False):
    """Return (status, content_type, body_or_None). Never raises for HTTP errors."""
    req = urllib.request.Request(url, method='HEAD' if head else 'GET',
                                headers={'User-Agent': UA, 'Accept': '*/*'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ctype = r.headers.get('content-type', '')
            body = None if head else r.read(400000)
            return r.status, ctype, body
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('content-type', ''), None
    except Exception as e:                                  # timeouts, DNS, TLS
        return 0, 'error: %s' % type(e).__name__, None


def status_only(url, timeout):
    """HEAD, and fall back to a one-byte GET where HEAD is refused."""
    st, ct, _ = get(url, timeout, head=True)
    if st in (403, 405, 501) or st == 0:
        st, ct, _ = get(url, timeout)
    return st, ct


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
    if a.external == 'yes' and external:
        with ThreadPoolExecutor(max(2, a.concurrency // 2)) as pool:
            ext_res = list(pool.map(lambda u: (u, status_only(u, a.timeout)), sorted(external)))
        down = [(u, st) for u, (st, _ct) in ext_res if st not in (200, 206, 204, 301, 302, 303, 307, 308)]

    for label, rows in (('page in the sitemap did not answer 200', broken_pages),
                        ('internal link or asset missing', missing),
                        ('asset answered 200 with HTML (soft 404)', soft)):
        if rows:
            print('  %s: %d' % (label, len(rows)))
            for url, why in rows[:40]:
                print('    %s  <- %s' % (why, url))
            if len(rows) > 40:
                print('    ... and %d more' % (len(rows) - 40))
    print('  external links not answering 2xx/3xx: %d of %d (not fatal: a gov site being down '
          'is not this repo\'s bug)' % (len(down), len(external)))
    def klass(st):
        if st in (404, 410):
            return 'gone'
        if st in (401, 403, 429):
            return 'blocked by a bot wall'
        if st == 0:
            return 'unreachable (timeout, DNS or TLS)'
        if st >= 500:
            return 'server error'
        return 'other %d' % st
    by_class = collections.Counter(klass(st) for _u, st in down)
    for name, n in by_class.most_common():
        print('    %-32s %d' % (name, n))
    gone = [u for u, st in down if st in (404, 410)]
    if gone:
        print('    gone (404/410), the list worth reading:')
        for url in gone[:40]:
            print('      %s' % url)

    fatal = len(broken_pages) + len(missing) + len(soft)
    print('live links: %d page(s), %d internal target(s), %d external, %d fatal'
          % (len(pages), len(internal), len(external), fatal))
    return 1 if fatal else 0


if __name__ == '__main__':
    sys.exit(main())
