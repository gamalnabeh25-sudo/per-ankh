#!/usr/bin/env python3
"""Every page that cites must load the popover that makes the citation readable.

A citation is an anchor that points at a list item inside the page's reference container:
<a href="#r12"> whose target is an element inside <div id="refs">. That is the structural
rule, and it is the only rule used here — the id may be r12 or 12, the anchor text may be
bracketed or a bare numeral, and nothing depends on a page's name.

The container's own id is not a citation target: <a href="#refs"> is a jump link, so it is
excluded by the rule itself, not by an exception. Navigation anchors elsewhere on the page
(#learning-details, #academy-courses) are excluded the same way — their targets are not
inside the reference container.

Why this gate exists: the script tag is not part of the build that writes a page, so a page
rebuilt from data or restored from an older snapshot silently loses it, and the click on
the citation lands at the bottom of the page. Measured 22 Dec: the injector wrote 169 pages
at 66731f13; seven later commits dropped the tag from 27 of them, and sites/01-hdbh-algyzh
never got it because its markers carry a bare numeral with no brackets. The count is
derived from page content every run, never from a list of names.

  python3 build/check_refpop_scope.py            # exit 1 if any page cites without it
  python3 build/check_refpop_scope.py --root DIR # another tree
  python3 build/check_refpop_scope.py --quiet    # one summary line only
"""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/assets/ref-popover.js'
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
        'meta', 'param', 'source', 'track', 'wbr'}


def _is_refs(attrs):
    d = dict(attrs)
    if d.get('id') == 'refs':
        return True
    return 'refs' in (d.get('class') or '').split()


class Page(HTMLParser):
    """Collects anchors and the ids that sit inside the reference container."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchors = []
        self.inner_ids = set()
        self.depth = 0
        self.refs_depth = None
        self.stack = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        ident = d.get('id')
        if tag not in VOID:
            self.stack.append(tag)
        if self.refs_depth is not None and ident:
            self.inner_ids.add(ident)
        if tag == 'a' and d.get('href', '').startswith('#'):
            self.anchors.append(d['href'][1:])
        if tag not in VOID:
            self.depth += 1
            if self.refs_depth is None and _is_refs(attrs):
                self.refs_depth = self.depth

    def handle_startendtag(self, tag, attrs):
        d = dict(attrs)
        if self.refs_depth is not None and d.get('id'):
            self.inner_ids.add(d['id'])
        if tag == 'a' and d.get('href', '').startswith('#'):
            self.anchors.append(d['href'][1:])

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack:
            self.stack.pop()
        if self.refs_depth is not None and self.depth == self.refs_depth:
            self.refs_depth = None
        if self.depth:
            self.depth -= 1


def target(ids, ident):
    """The component tries id, then id[1:] when it starts with r, then 'r'+id."""
    if ident in ids:
        return ident
    if ident.startswith('r') and ident[1:] in ids:
        return ident[1:]
    if ('r' + ident) in ids:
        return 'r' + ident
    return None


def marker_count(html):
    p = Page()
    p.feed(html)
    p.close()
    if not p.inner_ids:
        return 0
    n = 0
    for ident in p.anchors:
        if not ident:
            continue
        if target(p.inner_ids, ident) is not None:
            n += 1
    return n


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
    quiet = '--quiet' in args
    bad = []
    cited = 0
    for path in pages(root):
        with open(path, encoding='utf-8') as f:
            html = f.read()
        n = marker_count(html)
        if not n:
            continue
        cited += 1
        if SRC in html:
            continue
        bad.append((os.path.relpath(path, root), n))
    for rel, n in bad:
        if not quiet:
            print('MISSING %-52s %d citation(s) into the reference list, no ref-popover.js'
                  % (rel, n))
    print('refpop scope: %d page(s) cite, %d load the popover, %d cite without it'
          % (cited, cited - len(bad), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
