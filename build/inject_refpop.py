#!/usr/bin/env python3
"""Put the reference popover on the pages that have a citation marker.

A marker is an anchor the page already carries — <a href="#4">[4]</a> — whose target is an
id inside the page's reference container. The rule is taken from
build/check_refpop_scope.py by importing its parser, so the injector and the gate cannot
disagree about which pages need the script: a page with no marker gets nothing added, and
the component's first line returns before it styles or listens.

The script tag is deferred: the page's own words are the content, and a popover that
blocks the first paint would be a component the reader pays for before reading.

Idempotent: a page that already loads ref-popover.js is left alone.

  python3 build/inject_refpop.py --check     # report what is missing, change nothing
  (--root DIR points it at another tree; it defaults to this file's tree.)
  python3 build/inject_refpop.py             # write the pages

--skip-file FILE lists pages held back by another patch; they are not written, so a
commit of this change can never stage a page that is carrying work of its own.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_refpop_scope import Page  # noqa: E402  (same directory)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/assets/ref-popover.js?v=1'
TAG = '<script src="%s" defer></script>' % SRC

A_HREF = re.compile(r'<a\b[^>]*\bhref="#([^"]+)"[^>]*>(.*?)</a>', re.S)
LI_ID = re.compile(r'<li\b[^>]*\bid="([^"]+)"', re.S)
TAG_RE = re.compile(r'<[^>]+>')
MARKER_TEXT = re.compile(r'^\[[^\]]{1,6}\]$')


def plain(s):
    return re.sub(r'\s+', ' ', TAG_RE.sub('', s)).strip()


def li_ids(html):
    return set(LI_ID.findall(html))


def target(html_ids, ident):
    """The component tries id, then id[1:] when it starts with r, then 'r'+id."""
    if ident in html_ids:
        return ident
    if ident.startswith('r') and ident[1:] in html_ids:
        return ident[1:]
    if ('r' + ident) in html_ids:
        return 'r' + ident
    return None


def has_marker(html):
    """True when an anchor on the page resolves into the reference container.

    This is the same rule build/check_refpop_scope.py gates on, and it imports that
    gate's parser so the two cannot drift: the target must be an id inside the
    container marked id="refs" (or class="refs"), the id may be r12 or 12, and the
    anchor text may be [12], a bare numeral or nothing at all. A page whose markers
    carry a bare Arabic-Indic numeral (sites/01-hdbh-algyzh) is a citing page.
    """
    page = Page()
    page.feed(html)
    page.close()
    for ident in page.anchors:
        if not ident:
            continue
        if target(page.inner_ids, ident) is not None:
            return True
    return False


def pages(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames
                             if not d.startswith('.') and d != 'node_modules'
                             and d != 'assets')
        if 'index.html' in filenames:
            out.append(os.path.join(dirpath, 'index.html'))
    return sorted(out)


def main():
    args = sys.argv[1:]
    root = ROOT
    if '--root' in args:
        root = args[args.index('--root') + 1]
    skip = set()
    if '--skip-file' in args:
        with open(args[args.index('--skip-file') + 1], encoding='utf-8') as f:
            skip = {ln.strip() for ln in f if ln.strip()}
    check = '--check' in args
    write = 0
    need = 0
    marked = 0
    held = 0
    for path in pages(root):
        with open(path, encoding='utf-8') as f:
            html = f.read()
        rel = os.path.relpath(path, root)
        if rel in skip:
            held += 1
            continue
        if SRC.split('?')[0] in html:
            marked += 1
            continue
        if not has_marker(html):
            continue
        need += 1
        if check:
            print('MISSING %s' % rel)
            continue
        i = html.rfind('</body>')
        if i < 0:
            print('SKIP %s (no </body>)' % rel)
            continue
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html[:i] + TAG + html[i:])
        write += 1

    if check:
        print('refpop: %d page(s) have a marker and no script, %d already load it, %d held'
              % (need, marked, held))
        return 1 if need else 0
    print('refpop: %d page(s) written, %d already had it, %d held' % (write, marked, held))
    return 0


if __name__ == '__main__':
    sys.exit(main())
