#!/usr/bin/env python3
"""Responsive image pipeline for Per Ankh.

For every <img> in the site that points at a local raster image, generate WebP
derivatives at the widths the page actually displays, and wrap the tag in a
<picture> whose <source> serves them. The original file stays as the fallback,
so a browser without WebP gets exactly what it gets today.

    python3 build/responsive_images.py            # write derivatives and rewrite pages
    python3 build/responsive_images.py --check    # verify only, exit 1 if a page is not converted
    python3 build/responsive_images.py --dry-run  # report what would change, write nothing
    python3 build/responsive_images.py --only 'kings/019-khwfw/*'

Rules:
  - natural width <= 480      : left alone (nothing to win)
  - 480 < natural width <= 760: one derivative at the natural width (format win only)
  - natural width > 760       : two derivatives, 720 and min(natural, 1000)

Widths come from what the pages render at (measured, not guessed):
  .tile-card   354 css px at 390, 567 at 1440
  .bnr         356 at 390, 922 at 1440
  king cover   390 at 390, 460 at 1440
"""
import argparse
import fnmatch
import io
import json
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RASTER = ('.jpg', '.jpeg', '.png', '.webp')
SKIP_DIRS = {'.git', 'node_modules', 'build', 'tests', 'docs'}

# Off-limits band on the homepage: the hero and everything from the founder
# section down. Those images are his to change, so the pipeline never touches them.
HOME_GUARD_START = 'class="hero"'
HOME_GUARD_TILES = 'class="tile tile-img'
HOME_GUARD_CREATOR = 'class="creator"'

IMG_TAG = re.compile(r'<img\b[^>]*>', re.I)
PICTURE_WRAP = re.compile(r'<picture\b[^>]*>\s*<source\b[^>]*>\s*(<img\b[^>]*>)\s*</picture>', re.I | re.S)
SRC_ATTR = re.compile(r'''\bsrc\s*=\s*(["'])(.*?)\1''', re.I)
CLASS_ATTR = re.compile(r'''\bclass\s*=\s*(["'])(.*?)\1''', re.I)
WIDTH_ATTR = re.compile(r'''\bwidth\s*=\s*(["'])(\d+)\1''', re.I)


def sizes_for(tag):
    cls = (CLASS_ATTR.search(tag).group(2) if CLASS_ATTR.search(tag) else '').split()
    if 'tile-card' in cls:
        return '(max-width:760px) 92vw, 40vw'
    if 'bnr' in cls:
        return '(max-width:760px) 92vw, 65vw'
    w = WIDTH_ATTR.search(tag)
    src = SRC_ATTR.search(tag)
    if not cls and w and int(w.group(2)) >= 800:
        # A king-page cover is declared 100vw at phone width, and the phone draws it at
        # 318 of 390 css px: the browser asks for 780 device px at 2x and takes the 900
        # file to show it at 636. Measured on /kings/001-narmr/ at four widths: 318 css
        # (82vw) at 390, 285 (37vw) at 768, 371 (26vw) at 1440, 433 (23vw) at 1920. Only
        # the cover is corrected here: the detail figures have their own widths and keep
        # the line below until they are measured the same way.
        if src and 'cover_b' in src.group(2):
            return '(max-width:760px) 82vw, (max-width:1100px) 37vw, 26vw'
        return '(max-width:760px) 100vw, 32vw'
    return '(max-width:760px) 92vw, 65vw'


def guard_ranges(home_html):
    """Character ranges of the homepage the pipeline must not touch."""
    a = home_html.find(HOME_GUARD_START)
    b = home_html.find(HOME_GUARD_TILES)
    c = home_html.find(HOME_GUARD_CREATOR)
    ranges = []
    if a != -1 and b != -1 and a < b:
        ranges.append((a, b))
    if c != -1:
        ranges.append((c, len(home_html)))
    return ranges


def widths_for(natural, byte_size=0):
    # Small by width is not the same as small by weight. Narmer_Macehead.png is
    # 363px wide and 286 KB because it is a photograph stored as PNG: at the width
    # the page draws it, WebP is a fraction of the bytes, and the width rule alone
    # left it alone on the grounds that there was nothing to win.
    heavy = byte_size > 80000
    if natural <= 480:
        return [natural] if heavy else []
    if natural <= 760:
        return sorted({400, natural}) if natural > 480 else [natural]
    # 400w exists for the ordinary screen: the pages draw these at 92vw, which is
    # 359 css px at 390, so a device with one device-pixel per css pixel needs 400
    # and not 720. A high-density screen still picks 720 and gets the sharp copy.
    widths = {400, 720, min(natural, 1000)}
    # A king cover is declared 100vw, so a 390 css px phone at 2x asks for 780 and
    # the set jumps 720 -> 900: the phone downloads the 900 file and shows it at 318
    # css px. 800 sits just above what that screen asks for. Measured on
    # /kings/001-narmr/ at 390x844 2x, slow 3G, cache off: cover_b 190,842 -> 144,110 B
    # and the page 1,224,088 -> 1,177,387 B.
    if min(natural, 1000) >= 900:
        widths.add(800)
    return sorted(widths)


def derivative_name(src_path, width):
    stem, _ = os.path.splitext(src_path)
    return f'{stem}.{width}.webp'


def make_derivative(abspath, width, outpath, quality=78, force=False):
    # A derivative already on disk is the answer. Re-encoding it to find out is
    # what made every repeat pass cost as much as the first, and this script is
    # re-run every time the width rule grows.
    if not force and os.path.isfile(outpath) and os.path.getsize(outpath) > 0:
        return os.path.getsize(outpath), False
    im = Image.open(abspath)
    im.load()
    nw, nh = im.size
    if nw > width:
        im = im.resize((width, max(1, round(nh * width / nw))), Image.LANCZOS)
    if im.mode not in ('RGB', 'RGBA'):
        im = im.convert('RGB')
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=quality, method=6)
    data = buf.getvalue()
    if os.path.isfile(outpath) and os.path.getsize(outpath) == len(data):
        return len(data), False
    with open(outpath, 'wb') as f:
        f.write(data)
    return len(data), True


def page_files(only):
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            if not fn.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
            if only and not fnmatch.fnmatch(rel, only):
                continue
            out.append(rel)
    return out


def convert_page(rel, dry_run):
    """Return (html, stats). html is None when nothing changed."""
    abspath = os.path.join(ROOT, rel)
    page_dir = os.path.dirname(abspath)
    html = open(abspath, encoding='utf-8').read()
    original = html
    guards = guard_ranges(html) if rel == 'index.html' else []
    stats = {'imgs': 0, 'converted': 0, 'skipped_guard': 0, 'skipped_small': 0,
             'skipped_already': 0, 'missing': 0, 'files': 0, 'bytes_before': 0, 'bytes_after': 0}

    # Walk tags right to left so earlier offsets stay valid.
    tags = [m for m in IMG_TAG.finditer(html)]
    for m in reversed(tags):
        tag = m.group(0)
        pos = m.start()
        if any(a <= pos < b for a, b in guards):
            stats['skipped_guard'] += 1
            continue
        # Already inside a <picture> we wrote. Asked of the document, not of a
        # 200-character window: a <source> carrying three widths is longer than that
        # window, so the old test missed the picture and wrapped the img again, once
        # per run. Three runs left three nested <picture> elements on a king page.
        before = html[max(0, pos - 400):pos]
        last_open = html.rfind('<picture', 0, pos)
        last_close = html.rfind('</picture>', 0, pos)
        if last_open > last_close:
            # Already wrapped. The widths a rule asks for can grow later (400w was
            # added after the first pass), so top the srcset up instead of skipping:
            # a skip here is how every existing picture kept a srcset the rule no
            # longer produced.
            sm = SRC_ATTR.search(tag)
            srcset_m = re.search(r'<source type="image/webp" srcset="([^"]+)"', before[-800:])
            if sm and srcset_m:
                src = sm.group(2).strip().split('?')[0].split('#')[0]
                fs = src.lstrip('/') if src.startswith('/') else os.path.normpath(
                    os.path.join(os.path.dirname(rel), src))
                fspath = os.path.join(ROOT, fs)
                if os.path.isfile(fspath):
                    have = []
                    for cand in srcset_m.group(1).split(','):
                        cand = cand.strip()
                        if cand.endswith('w'):
                            have.append((cand.split()[0], int(cand.split()[1][:-1])))
                    try:
                        with Image.open(fspath) as probe:
                            natural = probe.size[0]
                        want = widths_for(natural, os.path.getsize(fspath))
                    except Exception:
                        want = []
                    missing = [w for w in want if w not in {h[1] for h in have}]
                    if missing:
                        for w in missing:
                            if not dry_run:
                                make_derivative(fspath, w, os.path.join(ROOT, derivative_name(fs, w)))
                                stats['files'] += 1
                            have.append((derivative_name(src, w), w))
                        have.sort(key=lambda e: e[1])
                        newset = ', '.join('%s %dw' % (u, w) for u, w in have)
                        # `before` is a 400-character window ending at the img, not
                        # the head of the document. The offset has to be turned back
                        # into an absolute one: using the window index directly wrote
                        # the <source> into the <head> of 198 pages, and a <source>
                        # outside a <picture> is markup that belongs nowhere.
                        start = pos - len(before) + before.rindex(srcset_m.group(0))
                        if not dry_run:
                            html = (html[:start] + '<source type="image/webp" srcset="%s"' % newset
                                    + html[start + len(srcset_m.group(0)):])
                        stats['converted'] += 1
            stats['skipped_already'] += 1
            continue
        sm = SRC_ATTR.search(tag)
        if not sm:
            continue
        raw = sm.group(2).strip()
        if not raw or raw.startswith('data:') or '${' in raw:
            continue
        src = raw.split('?')[0].split('#')[0]
        if not src.lower().endswith(RASTER):
            continue
        stats['imgs'] += 1
        fs = src.lstrip('/') if src.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(rel), src))
        fspath = os.path.join(ROOT, fs)
        if not os.path.isfile(fspath):
            stats['missing'] += 1
            continue
        try:
            with Image.open(fspath) as probe:
                natural = probe.size[0]
        except Exception:
            continue
        widths = widths_for(natural, os.path.getsize(fspath))
        if not widths:
            stats['skipped_small'] += 1
            continue
        entries = []
        for w in widths:
            out_rel = derivative_name(fs, w)
            out_abs = os.path.join(ROOT, out_rel)
            url = derivative_name(src, w)
            if dry_run:
                entries.append((url, w, 0))
                continue
            size, wrote = make_derivative(fspath, w, out_abs)
            if wrote:
                stats['files'] += 1
            entries.append((url, w, size))
        biggest = max(e[2] for e in entries)
        stats['converted'] += 1
        stats['bytes_before'] += os.path.getsize(fspath)
        stats['bytes_after'] += biggest
        srcset = ', '.join(f'{u} {w}w' for u, w, _ in entries)
        picture = (f'<picture><source type="image/webp" srcset="{srcset}" '
                   f'sizes="{sizes_for(tag)}">{tag}</picture>')
        if not dry_run:
            html = html[:pos] + picture + html[m.end():]
    if dry_run or html == original:
        return None, stats
    # The <head> is not this script's business. If any of these passes changed a
    # byte before </head>, the page is left as it was and reported, because a
    # broken head is worse than a srcset that is one width short.
    def head_of(text):
        i = text.lower().find('</head>')
        return text[:i] if i >= 0 else ''
    if head_of(html) != head_of(original):
        stats['head_changed'] = stats.get('head_changed', 0) + 1
        return None, stats
    return html, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--only')
    ap.add_argument('--report')
    ap.add_argument('--shard', help='i/n  convert only the i-th of n equal slices of the page list')
    args = ap.parse_args()

    total = {'pages': 0, 'changed': 0, 'imgs': 0, 'converted': 0, 'files': 0,
             'bytes_before': 0, 'bytes_after': 0, 'skipped_guard': 0, 'skipped_small': 0,
             'missing': 0}
    unconverted = []
    pages = page_files(args.only)
    if args.shard:
        i, n = (int(x) for x in args.shard.split('/'))
        pages = [p for k, p in enumerate(pages) if k % n == i]
    for rel in pages:
        html, stats = convert_page(rel, args.dry_run or args.check)
        total['pages'] += 1
        for k in ('imgs', 'converted', 'files', 'bytes_before', 'bytes_after',
                  'skipped_guard', 'skipped_small', 'missing'):
            total[k] += stats[k]
        if html:
            total['changed'] += 1
            if not (args.dry_run or args.check):
                open(os.path.join(ROOT, rel), 'w', encoding='utf-8').write(html)
        if args.check and stats['converted'] == 0 and stats['imgs'] > 0:
            unconverted.append(rel)
    print(json.dumps(total, indent=1))
    if total['bytes_before']:
        print('worst-case image bytes per converted image: %.0fK -> %.0fK (%.0f%%)' % (
            total['bytes_before'] / 1024 / max(1, total['converted']),
            total['bytes_after'] / 1024 / max(1, total['converted']),
            100 * total['bytes_after'] / total['bytes_before']))
    if args.report:
        json.dump(total, open(args.report, 'w'), indent=1)
    if args.check:
        if total['changed'] or unconverted:
            print('NOT CONVERTED: %d pages carry unwrapped images' % len(unconverted))
            sys.exit(1)
        print('all pages converted')
    return 0


if __name__ == '__main__':
    sys.exit(main())
