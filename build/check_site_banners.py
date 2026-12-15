#!/usr/bin/env python3
"""Every site section says whether its banner is a photograph or a base card.

The coverage number moved three times in one afternoon because the denominator
lived in whichever script did the counting: 119 banners, then 78, then 75. The
number that decides whether a page is ready cannot be the one nobody can
reproduce, so the label lives in the data:

    "banner": "image_slot"   the section should carry a photograph of its monument
    "banner": "base_card"    the banner is the designed card, by design: highlights,
                             importance, counts, a links hub - there is no photograph
                             to look for
    "banner": "no_banner"    the section draws no banner at all

Counting is then a read, not an opinion: a photograph exists when the section id
appears in data/sites/photos-<site>.json.

The gate fails on a structural fault, not on low coverage - a page with no
photograph is a gap to fill, not a broken build:

    python3 build/check_site_banners.py
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = ('image_slot', 'base_card', 'no_banner')


def sites():
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'sites', '*.json'))):
        sid = os.path.basename(f)[:-5]
        if sid == 'index' or sid.startswith('photos-'):
            continue
        yield sid, f


def photos(sid):
    p = os.path.join(ROOT, 'data', 'sites', 'photos-%s.json' % sid)
    if not os.path.exists(p):
        return set()
    return {x['section'] for x in json.load(open(p, encoding='utf-8')).get('photos', [])}


def main():
    problems, rows = [], []
    tot = {k: 0 for k in KINDS}
    covered = 0
    for sid, f in sites():
        d = json.load(open(f, encoding='utf-8'))
        have = photos(sid)
        slots = 0
        got = 0
        for s in d.get('sections') or []:
            kind = s.get('banner')
            if kind not in KINDS:
                problems.append('data/sites/%s.json section %s: banner is %r, expected one of %s'
                                % (sid, s.get('id'), kind, ', '.join(KINDS)))
                continue
            tot[kind] += 1
            if kind == 'image_slot':
                slots += 1
                if s['id'] in have:
                    got += 1
                    banner = os.path.join(ROOT, 'sites', sid, 'banners', '%s.webp' % s['id'])
                    if not os.path.exists(banner):
                        problems.append('%s/%s is labelled image_slot and has a photo record '
                                        'but no banner file' % (sid, s['id']))
            elif kind == 'base_card' and s['id'] in have:
                problems.append('%s/%s is labelled base_card but carries a photograph: '
                                'one of the two is wrong' % (sid, s['id']))
        covered += got
        if slots:
            rows.append('  %-16s %2d/%-2d' % (sid, got, slots))
    print('banner slots: image_slot %d | base_card %d | no_banner %d'
          % (tot['image_slot'], tot['base_card'], tot['no_banner']))
    print('\n'.join(rows))
    print('photographs in image slots: %d/%d = %d%%'
          % (covered, tot['image_slot'], round(100 * covered / tot['image_slot']) if tot['image_slot'] else 0))
    for p in problems:
        print('FAIL ' + p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
