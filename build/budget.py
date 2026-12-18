#!/usr/bin/env python3
"""A page weight budget that measures the site instead of trusting a spreadsheet.

Two days of work took 1.37 MB off the king pages and 2.0 MB off the beliefs
section. Nothing stopped the next change from putting it back, and a page that
doubles in weight does not fail any existing guard: the markup is valid, the
links resolve, the fonts are covered. It is just slow.

    python3 build/budget.py                        # measure and compare
    python3 build/budget.py --only /               # one page
    python3 build/budget.py --write --note "why"   # record new measurements

build/budget.json holds MEASUREMENTS. The cap is the measurement times the
headroom in the same file, computed here, never stored as if it were the
measurement: a line that says 3.3 MB and a line that says 3.6 MB must not both
claim to be the same number.

A page may name its own profile. The home page does not finish loading on slow
3G inside two minutes, so weighing it there measures the timeout, not the page.

A page may also carry named components: a URL pattern with its own measurement,
so the line item that matters can move on its own.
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


def measure(paths, profile, base, components=None):
    env = dict(os.environ)
    env['PROFILE'] = profile
    env['BASE_URL'] = base
    env['COMPONENTS'] = json.dumps(components or [])
    env.setdefault('CHROME_PATH', '/usr/bin/google-chrome')
    r = subprocess.run(['node', MEASURE] + paths, capture_output=True, text=True,
                       env=env, timeout=1800)
    if r.returncode != 0:
        print(r.stderr[-800:])
        raise SystemExit('measurement failed')
    return json.loads(r.stdout)


def components_of(pages, targets):
    out = []
    for t in targets:
        for name, c in (pages.get(t) or {}).get('components', {}).items():
            out.append({'name': name, 'pattern': c['pattern']})
    return out


def run(rows, pages, headroom):
    over = 0
    for r in rows:
        entry = pages[r['path']]
        print('  %-26s [%s]' % (r['path'], entry.get('profile') or 'file default'))
        m = entry['measured']
        for key, label in (('first_load_bytes', 'first load'), ('full_scroll_bytes', 'full scroll')):
            got, was = r[key], m[key]
            cap = int(was * headroom)
            flag = ''
            if got > cap:
                flag = '  OVER'; over += 1
            print('      %-13s measured %9d  was %9d  cap %9d (%3.0f%%)%s'
                  % (label, got, was, cap, 100.0 * got / cap, flag))
        if not entry.get('note') and r['full_scroll_bytes'] - r['first_load_bytes'] < 8000:
            print('      note          full scroll is within %d B of first load: the scroll '
                  'step adds almost nothing here, so this line is a floor'
                  % (r['full_scroll_bytes'] - r['first_load_bytes']))
        if entry.get('note'):
            print('      note          %s' % entry['note'])
        for name, c in (entry.get('components') or {}).items():
            got = (r.get('components') or {}).get(name, 0)
            cap = int(c['measured_bytes'] * headroom)
            flag = ''
            if got > cap:
                flag = '  COMPONENT OVER'; over += 1
            print('      %-13s measured %9d  was %9d  cap %9d (%3.0f%%)%s  <- %s'
                  % ('component', got, c['measured_bytes'], cap, 100.0 * got / cap, flag, name))
    return over


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--note')
    ap.add_argument('--only', help='measure only this page path')
    ap.add_argument('--base')
    a = ap.parse_args()

    cfg = json.load(open(BUDGET, encoding='utf-8'))
    base = a.base or cfg['base']
    headroom = cfg.get('headroom', 1.10)
    if isinstance(headroom, str):
        headroom = 1.10
    pages = cfg['pages']
    targets = [a.only] if a.only else sorted(pages)
    comps = components_of(pages, targets)

    groups = {}
    for t in targets:
        groups.setdefault(pages[t].get('profile') or cfg['profile'], []).append(t)

    if a.write:
        if not a.note:
            print('--write needs --note "why these numbers moved"')
            return 2
        rows = []
        for prof, group in groups.items():
            rows += measure(group, prof, base, comps)
        for r in rows:
            entry = pages[r['path']]
            entry['measured'] = {'first_load_bytes': r['first_load_bytes'],
                                 'full_scroll_bytes': r['full_scroll_bytes']}
            for name, c in (entry.get('components') or {}).items():
                c['measured_bytes'] = (r.get('components') or {}).get(name, 0)
        cfg['measured_on'] = time.strftime('%Y-%m-%d')
        cfg['note'] = a.note
        json.dump(cfg, open(BUDGET, 'w', encoding='utf-8'), indent=1, sort_keys=True)
        print('budget.json written: %d page(s) measured on %s' % (len(rows), cfg['measured_on']))
        for r in rows:
            print('  %-26s first %9d  full %9d' % (r['path'], r['first_load_bytes'], r['full_scroll_bytes']))
            for name, v in (r.get('components') or {}).items():
                print('      %-40s %9d' % (name, v))
        return 0

    rows = []
    for prof, group in groups.items():
        rows += measure(group, prof, base, comps)
    print('budget: measured %s against %s' % (time.strftime('%Y-%m-%d'), cfg['measured_on']))
    print('        cap = measurement + %d%% headroom; a page may name its own profile'
          % round((headroom - 1) * 100))
    over = run(rows, pages, headroom)
    print('budget: %d page(s), %d over' % (len(rows), over))
    return 1 if over else 0


if __name__ == '__main__':
    sys.exit(main())
