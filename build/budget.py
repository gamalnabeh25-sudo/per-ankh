#!/usr/bin/env python3
"""A page weight budget that measures the site instead of trusting a spreadsheet.

Two days of work took 1.37 MB off the king pages and 2.0 MB off the beliefs
section. Nothing stopped the next change from putting it back, and a page that
doubles in weight does not fail any existing guard: the markup is valid, the
links resolve, the fonts are covered. It is just slow.

    python3 build/budget.py            # measure and compare, exit 1 over budget
    python3 build/budget.py --write --note "why these numbers moved"

The unit is bytes transferred at 390x844 DPR2 with cache off, on the profile
named in build/budget.json. Two numbers per page: what a visitor pays before the
page is usable (first load) and what it costs if they read it (full scroll).
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUDGET = os.path.join(ROOT, 'build', 'budget.json')
MEASURE = os.path.join(ROOT, 'build', 'measure_weight.js')


def measure(paths, profile, base):
    env = dict(os.environ)
    env['PROFILE'] = profile
    env['BASE_URL'] = base
    env.setdefault('CHROME_PATH', '/usr/bin/google-chrome')
    r = subprocess.run(['node', MEASURE] + paths, capture_output=True, text=True,
                       env=env, timeout=900)
    if r.returncode != 0:
        print(r.stderr[-800:])
        raise SystemExit('measurement failed')
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--note')
    ap.add_argument('--base', default='https://per-ankh-egypt.vercel.app')
    a = ap.parse_args()

    cfg = {}
    if os.path.exists(BUDGET):
        cfg = json.load(open(BUDGET, encoding='utf-8'))
    profile = cfg.get('profile', 'slow3g')
    pages = cfg.get('pages') or {}

    if a.write:
        if not a.note:
            print('--write needs --note "why these numbers moved"')
            return 2
        rows = measure(sorted(pages), profile, a.base)
        for r in rows:
            pages[r['path']] = {
                'first_load_bytes': int(r['first_load_bytes'] * 1.10),
                'full_scroll_bytes': int(r['full_scroll_bytes'] * 1.10),
            }
        cfg = {
            'profile': profile,
            'measured_on': time.strftime('%Y-%m-%d'),
            'base': a.base,
            'note': a.note,
            'headroom': '10% over the measurement of that date',
            'pages': pages,
        }
        json.dump(cfg, open(BUDGET, 'w', encoding='utf-8'), indent=1, sort_keys=True)
        print('budget.json written for %d page(s), profile %s, %s' % (len(pages), profile, cfg['measured_on']))
        for r in rows:
            print('  %-26s first %8d  full %8d' % (r['path'], r['first_load_bytes'], r['full_scroll_bytes']))
        return 0

    if not pages:
        print('no budget to check: build/budget.json is empty')
        return 2
    rows = measure(sorted(pages), profile, a.base)
    over = 0
    print('budget: profile %s, measured %s, base %s' % (profile, cfg.get('measured_on'), a.base))
    for r in rows:
        b = pages[r['path']]
        f, fb = r['first_load_bytes'], b['first_load_bytes']
        s, sb = r['full_scroll_bytes'], b['full_scroll_bytes']
        flag = ''
        if f > fb:
            flag += '  FIRST OVER'; over += 1
        if s > sb:
            flag += '  FULL OVER'; over += 1
        print('  %-26s first %8d of %8d (%3.0f%%)   full %8d of %8d (%3.0f%%)%s'
              % (r['path'], f, fb, 100.0 * f / fb, s, sb, 100.0 * s / sb, flag))
    print('budget: %d page(s), %d over' % (len(rows), over))
    return 1 if over else 0


if __name__ == '__main__':
    sys.exit(main())
