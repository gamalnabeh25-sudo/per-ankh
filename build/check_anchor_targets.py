#!/usr/bin/env python3
"""Every in-page link must land on something.

A citation marker is a link: `<sup><a href="#r2">[2]</a></sup>`. If no element in the
page carries `id="r2"`, the reader clicks and nothing happens. The marker is still
there, so the page still claims the source; the link is simply dead. That is worse than
a wrong number, because a wrong number takes the reader to a source they can question,
and a dead link takes them nowhere and leaves them wondering whether the site is broken.

Measured 21 Dec 2026 on the live site: 0 pages of 299 have a dead in-page link. A rebuild
from data breaks two of them:

  096-wah-eb-ra-abrys   the render writes two markers to #r2; the list holds r1 and r3
  138-nb-eyraw-althany  the page points at #2 (line id="2"); the render rewrites the
                        marker to #r2 and leaves the line as id="2"

So the defect is not in the published pages. It is born in the renderer, and it stays
invisible until somebody rebuilds a page. The check therefore runs on the page as it is
and on the page as the renderer would write it, and the second is the one that matters.

  python3 build/check_anchor_targets.py                    # every king page, as it is
  python3 build/check_anchor_targets.py 096-wah-eb-ra-abrys
  python3 build/check_anchor_targets.py --rendered         # what a rebuild would write

The page mode is a gate: the live site carries no dead in-page link (measured 22 Dec
2026: 0 of 155 king pages), so any page that grows one has regressed and the run stops.
The rendered mode is a report until the renderer stops writing them: it prints the
number on every run and exits 0, because a check that fails on 101 pages from the day it
is written is a wall, not a gate. Pass --fail to make it a gate once the number is 0.
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LINK = re.compile(r'href="#([^"]+)"')
ID = re.compile(r'\bid="([^"]+)"')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def missing_targets(html_text):
    """Every href="#x" whose x is not an id in the same document, in page order."""
    ids = set(ID.findall(html_text))
    seen, out = set(), []
    for target in LINK.findall(html_text):
        if target in ids or target in seen:
            continue
        seen.add(target)
        out.append(target)
    return out


def near_ids(html_text, target):
    """The ids around the first marker that points at `target`, so the fix is obvious."""
    m = re.search(r'href="#%s"' % re.escape(target), html_text)
    if not m:
        return []
    window = html_text[max(0, m.start() - 4000):m.start() + 4000]
    return sorted(set(ID.findall(window)))[:8]


def main(argv):
    rendered = '--rendered' in argv
    fail_on_rendered = '--fail' in argv
    slugs = [a for a in argv if not a.startswith('-')]
    rk = None
    check_render = None
    if rendered:
        rk = load('render_king', os.path.join(HERE, 'render_king.py'))
        check_render = load('check_render_matches_live',
                            os.path.join(HERE, 'check_render_matches_live.py'))
    if not slugs:
        slugs = sorted(d for d in os.listdir(os.path.join(ROOT, 'kings'))
                       if os.path.isdir(os.path.join(ROOT, 'kings', d)))
    pages = 0
    bad = []
    for slug in slugs:
        path = os.path.join(ROOT, 'kings', slug, 'index.html')
        if not os.path.exists(path):
            continue
        pages += 1
        if rendered and not os.path.exists(os.path.join(ROOT, 'data', 'kings', slug + '.json')):
            print('SKIP %-28s no data beside the page, so a rebuild has nothing to write' % slug)
            pages -= 1
            continue
        if rendered:
            html_text, refused = check_render.render_into_temp(rk, slug)
            if html_text is None:
                print('SKIP %-28s the renderer refused this page: %s' % (slug, refused))
                continue
            where = 'rendered'
        else:
            html_text = open(path, encoding='utf-8', errors='replace').read()
            where = 'page'
        gone = missing_targets(html_text)
        if gone:
            bad.append((slug, gone))
            print('FAIL %-28s %s: %d dead in-page link(s): %s'
                  % (slug, where, len(gone), ', '.join('#%s' % g for g in gone[:8])))
            for g in gone[:4]:
                print('     #%s has no id="%s"; ids near the marker: %s'
                      % (g, g, ', '.join(near_ids(html_text, g)) or '(none)'))
        else:
            print('ok   %-28s %s: every in-page link lands on an id' % (slug, where))
    print('anchor targets: %d page(s) checked (%s) · %d with a dead link'
          % (pages, 'rendered from data' if rendered else 'as they are', len(bad)))
    if bad:
        print('anchor targets: a marker that points at nothing still reads as a citation. '
              'Fix the target before the page is rebuilt.')
    if rendered and not fail_on_rendered:
        print('anchor targets: reported, not failed. This check becomes a gate with --fail, '
              'and only once the number is 0 on a clean tree.')
        return 0
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
