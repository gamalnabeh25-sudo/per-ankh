#!/usr/bin/env python3
"""Every page in the sitemap must be reachable by clicking from the home page.

A page that exists and answers 200 is not a page a reader can find. The tombs
index and the tomb pages were reachable only from the sitemap, and a sitemap is
not a door. This walks the site from / like a visitor: only <a href> links, no
sitemap, no guessing, and reports every sitemap URL the walk never arrives at.

Usage:  python3 build/check_reachability.py [--max-depth N]
"""
import collections
import os
import re
import sys
from urllib.parse import urljoin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HREF = re.compile(r'<a\s[^>]*href="([^"]+)"', re.I)

# Routes a script builds at runtime: the link exists in the page a browser
# renders, not in the bytes. Named here one by one, never as a wildcard, so a
# new orphan cannot hide behind them.
RUNTIME = {
    '/community/article/': '/community/article/?id=',
    '/community/discussion/': '/community/discussion/?id=',
}


def page_file(url):
    """Map a site URL to the file that serves it, or None."""
    u = url.split('#')[0].split('?')[0]
    if not u.startswith('/'):
        return None
    p = u.strip('/')
    cand = os.path.join(ROOT, p)
    if os.path.isfile(cand):
        return cand
    if os.path.isfile(os.path.join(cand, 'index.html')):
        return os.path.join(cand, 'index.html')
    return None


def norm(u):
    u = u.split('#')[0].split('?')[0]
    if not u.endswith('/') and '.' not in os.path.basename(u):
        u += '/'
    if u == '/index.html':
        u = '/'          # the same page under two names is one page
    return u


def sitemap_urls():
    f = os.path.join(ROOT, 'sitemap.xml')
    if not os.path.isfile(f):
        return []
    raw = open(f, encoding='utf-8', errors='replace').read()
    out = []
    for m in re.finditer(r'<loc>([^<]+)</loc>', raw):
        u = re.sub(r'^https?://[^/]+', '', m.group(1).strip())
        out.append(norm(u or '/'))
    return out


def main():
    start = '/'
    seen = {start: 0}
    q = collections.deque([start])
    broken_relative = []
    while q:
        u = q.popleft()
        f = page_file(u)
        if not f:
            continue
        raw = open(f, encoding='utf-8', errors='replace').read()
        # href="..." inside a script is a string a script builds, not a link a
        # reader can click; reading those made this report nine "broken relative
        # links" that were all template fragments.
        raw = re.sub(r'<script\b[^>]*>.*?</script>', ' ', raw, flags=re.S | re.I)
        for h in HREF.findall(raw):
            if h.startswith(('http://', 'https://', 'mailto:', 'tel:', 'sms:', '#')):
                continue
            if h.startswith('/'):
                v = norm(h)
            else:
                # A relative href was skipped here, which meant a link written the
                # relative way was never walked and never counted: it could point
                # at a page that does not exist and this file would still print a
                # clean zero. Resolved against the page it sits on instead.
                base = u if u.endswith('/') else u.rsplit('/', 1)[0] + '/'
                target = os.path.normpath(os.path.join(base, h.split('#')[0].split('?')[0]))
                v = norm('/' + target.lstrip('/'))
                if not page_file(v):
                    broken_relative.append((u, h))
            if v in seen:
                continue
            if not page_file(v):
                continue
            seen[v] = seen[u] + 1
            q.append(v)

    site = sitemap_urls()
    missing = [u for u in site if u not in seen and u not in RUNTIME]
    runtime = [u for u in site if u in RUNTIME]
    reached_not_listed = sorted(u for u in seen if u != '/' and u not in site)
    print('crawl from /: %d pages reached | sitemap: %d URLs | not reachable by clicking: %d '
          '| linked only by a script at runtime: %d | reached but missing from the sitemap: %d'
          % (len(seen) - 1, len(site), len(missing), len(runtime), len(reached_not_listed)))
    for u in reached_not_listed[:10]:
        print('  NOT IN SITEMAP %s' % u)
    if missing:
        depth = collections.Counter()
        for u in missing:
            depth['/'.join(u.strip('/').split('/')[:2])] += 1
        print('  by area: %s' % ', '.join('%s (%d)' % (k, v) for k, v in depth.most_common(12)))
        for u in missing[:40]:
            print('  ORPHAN %s' % u)
        if len(missing) > 40:
            print('  ... and %d more' % (len(missing) - 40))
    deep = max(seen.values()) if seen else 0
    print('deepest click path: %d' % deep)
    for u, h in broken_relative[:10]:
        print('  BROKEN RELATIVE %s -> %s' % (u, h))
    if broken_relative:
        print('relative links that point at no page: %d' % len(broken_relative))
    return 1 if (missing or broken_relative) else 0


if __name__ == '__main__':
    sys.exit(main())
