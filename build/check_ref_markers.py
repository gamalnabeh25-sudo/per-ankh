#!/usr/bin/env python3
"""Refs cited in the data and markers the reader can see: the two sets must match.

A paragraph can carry a reference in data/kings/<slug>.json and the page can show no
`[n]` next to it. The reference exists, the citation is registered, and the visitor has
no way to reach it. check_page_vs_data compares the reference text and the link, and
check_refpop_scope compares the popover, so both pass while the marker is missing.

Two measures per page, set-level (not per paragraph, because a page's data paragraph and
its rendered <p> are not one-to-one):

  1. a ref id cited by some paragraph in the data with no `href="#r<id>"` in the page
  2. a `href="#r<id>"` in the page for a ref id no paragraph cites

Not wired into build/publish-c.sh yet: measured 2026-12-26 at 403 refs cited with no marker
and 63 markers with no citation across 154 pages, and a gate that cannot pass is a gate
somebody turns off. The number has to come down first.
"""
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def baseline(path):
    known = set()
    if not os.path.isfile(path):
        print('BASELINE MISSING: %s' % path)
        sys.exit(2)
    today = time.strftime('%Y-%m-%d')
    for n, raw in enumerate(open(path, encoding='utf-8'), 1):
        if not raw.strip() or raw.startswith('#'):
            continue
        key, _, rest = raw.partition('  |  ')
        key = key.strip()
        if not key:
            continue
        fields = dict((k, v.strip()) for k, v in re.findall(r'(owner|by)\s*:\s*([^|]+)', rest))
        by, owner = fields.get('by', ''), fields.get('owner', '')
        if not by or not owner:
            print('BASELINE UNOWNED line %d: %s' % (n, key[:70]))
            continue
        if by < today:
            print('BASELINE EXPIRED %-52s by: %s  owner: %s' % (key[:52], by, owner))
            continue
        known.add(key)
    return known


def main():
    import argparse
    ap = argparse.ArgumentParser(description='Refs cited in data vs [n] markers on the page.')
    ap.add_argument('target', nargs='?', default='')
    ap.add_argument('--baseline', default=os.path.join(ROOT, 'build', 'known_ref_marker_defects.txt'))
    ap.add_argument('--strict-baseline', action='store_true')
    a = ap.parse_args(sys.argv[1:])
    known = baseline(a.baseline)
    data_dir = os.path.join(ROOT, 'data', 'kings')
    pages = no_marker = orphan = 0
    produced, new = set(), []
    for name in sorted(os.listdir(data_dir)):
        if not name.endswith('.json'):
            continue
        slug = name[:-5]
        hp = os.path.join(ROOT, 'kings', slug, 'index.html')
        if not os.path.isfile(hp):
            continue
        try:
            d = json.load(open(os.path.join(data_dir, name), encoding='utf-8'))
        except Exception:
            continue
        if not (d.get('references') or []):
            continue
        pages += 1
        cited = set()
        for s in d.get('sections') or []:
            for p in s.get('paragraphs') or []:
                for i in (p.get('refs') or []):
                    cited.add(str(i))
        markers = set(re.findall(r'href="#r([^"]+)"', open(hp, encoding='utf-8').read()))
        rel = 'kings/%s/index.html' % slug
        for i in sorted(cited - markers):
            no_marker += 1
            line = '%-46s ref %s cited in data, no [%s] marker on the page' % (rel, i, i)
            produced.add(line)
            print(line)
            if line not in known:
                new.append(line)
        for i in sorted(markers - cited):
            orphan += 1
            line = '%-46s marker [%s] on the page, ref %s cited by no paragraph' % (rel, i, i)
            produced.add(line)
            print(line)
            if line not in known:
                new.append(line)
    stale = sorted(known - produced) if not a.target else []
    for k in stale:
        print('STALE %-70s matches no finding on this tree: drop the line' % k[:70])
    print('ref markers: %d page(s) compared | %d ref(s) cited with no marker | %d marker(s) with no citation'
          % (pages, no_marker, orphan))
    print('ref markers: %d known · %d new · %d stale' % (len(known), len(new), len(stale)))
    return 1 if (new or stale) else 0


if __name__ == '__main__':
    sys.exit(main())
