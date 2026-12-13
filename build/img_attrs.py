#!/usr/bin/env python3
"""Give every <img> a decoding hint and its natural size.

Two defects, neither of them about bytes:

  - no decoding="async" on 27 of 29 images below the fold on a king page, so the
    decoder can block the main thread while the reader scrolls;
  - no width/height on 12 of 29, so the page reflows when each image arrives.

The natural size is read from the file the tag points at, so the attributes say
what the image actually is. Where the file cannot be read, the tag is left alone
and reported rather than guessed at.

    python3 build/img_attrs.py            apply
    python3 build/img_attrs.py --check    verify, exit 1 if an image is missing either
    python3 build/img_attrs.py --dry-run  report, write nothing

index.html is the publisher's file and is skipped: the change belongs to him, and
the home page's band is not mine to touch.
"""
import argparse
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'node_modules', 'tests', 'build', 'docs'}
VERIFICATION = re.compile(r'^google[0-9a-f]{8,}\.html$', re.I)
SKIP_FILES = {'index.html'}
IMG = re.compile(r'<img\b[^>]*>', re.I)
SRC = re.compile(r'''\bsrc\s*=\s*(["'])(.*?)\1''', re.I)
DECODING = re.compile(r'''\bdecoding\s*=''', re.I)
WIDTH = re.compile(r'''\bwidth\s*=''', re.I)
HEIGHT = re.compile(r'''\bheight\s*=''', re.I)

_sizes = {}


def natural(rel, base=''):
    key = (rel, base)
    if key in _sizes:
        return _sizes[key]
    fp = os.path.join(ROOT, rel.lstrip('/')) if rel.startswith('/') else os.path.join(ROOT, base, rel)
    fp = os.path.normpath(fp)
    size = None
    if os.path.isfile(fp) and fp.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif')):
        try:
            with Image.open(fp) as im:
                size = im.size
        except Exception:
            size = None
    _sizes[key] = size
    return size


def fix_tag(tag, base=''):
    src = SRC.search(tag)
    if not src:
        return tag, 'no src'
    url = src.group(2).split('?')[0]
    if url.startswith(('http', '//', 'data:')):
        return tag, 'remote'
    out = tag
    added = []
    if not DECODING.search(out):
        out = out[:-1] + ' decoding="async">'
        added.append('decoding')
    if not (WIDTH.search(out) and HEIGHT.search(out)):
        size = natural(url, base)
        if size:
            out = out[:-1] + ' width="%d" height="%d">' % size
            added.append('size')
    return out, '+'.join(added) if added else 'complete'


def pages():
    for dp, dn, fns in os.walk(ROOT):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        for fn in sorted(fns):
            if fn.endswith('.html') and not VERIFICATION.match(fn):
                rel = os.path.relpath(os.path.join(dp, fn), ROOT)
                if rel in SKIP_FILES:
                    continue
                yield rel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    changed_pages = 0
    counts = {}
    problems = []
    for rel in pages():
        p = os.path.join(ROOT, rel)
        raw = open(p, encoding='utf-8').read()

        def sub(m):
            new, why = fix_tag(m.group(0), os.path.dirname(rel))
            counts[why.split('+')[0] if why in ('no src', 'remote', 'complete') else 'fixed'] = \
                counts.get(why.split('+')[0] if why in ('no src', 'remote', 'complete') else 'fixed', 0) + 1
            return new

        out = IMG.sub(sub, raw)
        if args.check:
            for m in IMG.finditer(raw):
                tag = m.group(0)
                src = SRC.search(tag)
                if not src or src.group(2).startswith(('http', '//', 'data:')):
                    continue
                miss = []
                if not DECODING.search(tag):
                    miss.append('decoding')
                if not (WIDTH.search(tag) and HEIGHT.search(tag)):
                    miss.append('width/height')
                if miss:
                    problems.append('%s: %s missing %s' % (rel, src.group(2).split('/')[-1], ', '.join(miss)))
            continue
        if out != raw:
            changed_pages += 1
            if not args.dry_run:
                open(p, 'w', encoding='utf-8').write(out)

    if args.check:
        for pr in problems[:15]:
            print('  ' + pr)
        print('%d image(s) missing an attribute' % len(problems))
        return 1 if problems else 0

    print('%d page(s) changed' % changed_pages)
    print('  ' + ', '.join('%s %d' % kv for kv in sorted(counts.items())))
    return 0


if __name__ == '__main__':
    sys.exit(main())
