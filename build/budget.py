#!/usr/bin/env python3
"""Page weight budget.

Estimates the bytes a browser actually fetches for a page: the HTML plus, for every
image, the candidate its srcset/sizes rules would select at phone width (390, DPR 2)
and desktop width (1440, DPR 1). No browser needed, so it runs in about a second and
can sit in a pre-push hook where it actually stops a bad push.

    python3 build/budget.py                 # check against build/budget.json
    python3 build/budget.py --write-budget  # rewrite the budget from the current tree
    python3 build/budget.py --report        # print every page's number

Budgets are per page class, in kilobytes, and are meant to be raised deliberately
with a reason, not nudged to make a red build go away.

Limitation, stated so nobody trusts it further than it goes: it measures what the
HTML references. Images a page builds in JavaScript are outside it, which today means
the 31 homepage king cards. Those are covered for existence by check_links.py and for
weight by the browser probe in tests/visual/.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'node_modules', 'tests', 'build', 'docs'}
BUDGET_FILE = os.path.join(ROOT, 'build', 'budget.json')
WIDTHS = (390, 1440)
DPR = {390: 2, 1440: 1}

IMG = re.compile(r'<img\b[^>]*>', re.I)
SRC = re.compile(r'''\bsrc\s*=\s*["']([^"']+)["']''', re.I)
SRCSET = re.compile(r'''\bsrcset\s*=\s*["']([^"']+)["']''', re.I)
SIZES = re.compile(r'''\bsizes\s*=\s*["']([^"']+)["']''', re.I)


def slot_px(sizes, viewport):
    if not sizes:
        return viewport
    # first entry whose media condition matches wins; an entry with no condition always matches
    for part in [p.strip() for p in sizes.split(',')]:
        m = re.match(r'(?:\(max-width:\s*(\d+)px\)\s*)?(\d+)vw$', part)
        if m:
            cond, vw = m.group(1), int(m.group(2))
            if cond is None or viewport <= int(cond):
                return viewport * vw / 100.0
            continue
        m2 = re.match(r'(?:\(max-width:\s*(\d+)px\)\s*)?(\d+)px$', part)
        if m2:
            cond, px = m2.group(1), int(m2.group(2))
            if cond is None or viewport <= int(cond):
                return px
    return viewport


def pick(cands, need):
    for w, b in sorted(cands):
        if w >= need:
            return b
    return sorted(cands)[-1][1]


PIC = re.compile(r'<picture>(.*?)</picture>', re.I | re.S)


def flatten(html):
    """A picture block becomes one img carrying the source's srcset and sizes, so the
    estimate sees the WebP candidates the browser would actually choose."""
    def rep(m):
        inner = m.group(1)
        bits = ['<img']
        sm = SRC.search(inner)
        ss = SRCSET.search(inner)
        sz = SIZES.search(inner)
        if sm:
            bits.append(f' src="{sm.group(1)}"')
        if ss:
            bits.append(f' srcset="{ss.group(1)}"')
        if sz:
            bits.append(f' sizes="{sz.group(1)}"')
        bits.append('>')
        return ''.join(bits)
    return PIC.sub(rep, html)


def page_bytes(page):
    path = os.path.join(ROOT, page)
    html = flatten(open(path, encoding='utf-8', errors='replace').read())
    out = {w: len(html.encode()) for w in WIDTHS}
    for tag in IMG.findall(html):
        sm = SRC.search(tag)
        if not sm:
            continue
        src = sm.group(1).split('?')[0]
        fspath = os.path.join(ROOT, src.lstrip('/')) if src.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(path), src))
        if not os.path.isfile(fspath):
            continue
        sizes = SIZES.search(tag).group(1) if SIZES.search(tag) else None
        ss = SRCSET.search(tag)
        if ss:
            cands = []
            for part in ss.group(1).split(','):
                bits = part.strip().split()
                if len(bits) != 2 or not bits[1].endswith('w'):
                    cands = []
                    break
                p = os.path.join(ROOT, bits[0].lstrip('/')) if bits[0].startswith('/') else os.path.normpath(os.path.join(os.path.dirname(path), bits[0]))
                if os.path.isfile(p):
                    cands.append((int(bits[1][:-1]), os.path.getsize(p)))
            if cands:
                for w in WIDTHS:
                    out[w] += pick(cands, slot_px(sizes, w) * DPR[w])
                continue
        size = os.path.getsize(fspath)
        for w in WIDTHS:
            out[w] += size
    return out


def page_class(page):
    if page == 'index.html':
        return 'home'
    if re.match(r'kings/\d{3}-', page):
        return 'king'
    if re.match(r'beliefs/[^/]+/index\.html$', page):
        return 'belief'
    if re.match(r'sites/[^/]+/index\.html$', page):
        return 'site'
    if re.match(r'(eras|dynasties)/[^/]+/index\.html$', page):
        return 'era'
    if page.count('/') == 1:
        return 'section-index'
    return 'other'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write-budget', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--headroom', type=float, default=1.15)
    args = ap.parse_args()

    pages = []
    for dp, dn, fns in os.walk(ROOT):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        for fn in sorted(fns):
            if fn.endswith('.html'):
                pages.append(os.path.relpath(os.path.join(dp, fn), ROOT))

    measured = {}
    worst = {}
    for p in pages:
        b = page_bytes(p)
        measured[p] = b
        cls = page_class(p)
        for w in WIDTHS:
            worst[(cls, w)] = max(worst.get((cls, w), 0), b[w])

    if args.write_budget:
        budget = {}
        for (cls, w), v in sorted(worst.items()):
            budget.setdefault(cls, {})[str(w)] = int(round(v * args.headroom / 1024.0))
        json.dump({'note': 'kilobytes a page class may fetch at each width; raise deliberately',
                   'budget': budget}, open(BUDGET_FILE, 'w'), indent=1)
        print('wrote', BUDGET_FILE)
        for cls in sorted(budget):
            print(' ', cls, budget[cls])
        return 0

    conf = json.load(open(BUDGET_FILE))['budget']
    over = []
    for p in pages:
        cls = page_class(p)
        if cls not in conf:
            continue
        for w in WIDTHS:
            limit = conf[cls][str(w)] * 1024
            if measured[p][w] > limit:
                over.append((p, w, measured[p][w], limit))
    if args.report:
        for p in sorted(pages, key=lambda x: -measured[x][1440])[:15]:
            print(f'{p:55} {measured[p][390]/1024:7.0f}K {measured[p][1440]/1024:7.0f}K')
    for p, w, got, limit in over:
        print(f'OVER BUDGET {p} at {w}px: {got/1024:.0f}K, budget {limit/1024:.0f}K')
    print(f'{len(pages)} pages checked, {len(over)} over budget')
    return 1 if over else 0


if __name__ == '__main__':
    sys.exit(main())
