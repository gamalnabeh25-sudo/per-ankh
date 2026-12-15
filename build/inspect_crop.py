#!/usr/bin/env python3
"""Look at a banner the way the reader will not: full frame, then each edge at 3x.

Two wrong claims came out of looking at a picture the normal way. A photo of the
Abu Simbel small temple was described as "the door and its visitors are out of
frame"; the crop had the doorway in the bottom-right corner with three visitors
standing in it. The picture was checked at thumbnail size, the doorway was three
millimetres wide, and the sentence was written from what the frame was expected to
hold rather than from what it held.

So the rule is a tool, not a promise: a photograph is read whole, then its four
edges are read again enlarged, before anything is written about it.

    python3 build/inspect_crop.py 13-abw-smbl s2            -> /tmp/crop-<site>-<sec>.jpg
    python3 build/inspect_crop.py --file path/to/image.jpg  -> /tmp/crop-file.jpg

The output is one sheet: the banner at the top, then the top, right, bottom and left
edge strips at 3x, each labelled. Open it with the eye tool; anything that would
embarrass the page - a visitor, a burned-in caption, a watermark, a car - shows up
in an edge strip or it is not there.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAND = 0.22          # the strip depth, as a fraction of the short side
ZOOM = 3.0


def strips(im):
    """Four edge bands: top and bottom full width, left and right through the middle."""
    w, h = im.size
    d = int(min(w, h) * BAND)
    mid = im.crop((0, h // 2 - d, w, h // 2 + d))
    return [('top', im.crop((0, 0, w, d))),
            ('bottom', im.crop((0, h - d, w, h))),
            ('left', mid.crop((0, 0, d, mid.size[1]))),
            ('right', mid.crop((w - d, 0, w, mid.size[1])))]


def sheet(im, label):
    """One sheet small enough to read: the whole frame, then each edge band enlarged."""
    w, h = im.size
    full = im.copy()
    full.thumbnail((900, 900))
    parts = []
    for name, band in strips(im):
        b = band.copy()
        # enlarge until the band's short side is 260px, then cap the long side
        scale = max(1.0, 260.0 / min(b.size))
        b = b.resize((int(b.size[0] * scale), int(b.size[1] * scale)), Image.LANCZOS)
        b.thumbnail((900, 340))
        parts.append((name, b))
    pad, head = 22, 18
    rows = [parts[0:2], parts[2:4]]
    row_h = [max(p.size[1] for _, p in r) for r in rows]
    width = max(full.size[0], max(sum(p.size[0] for _, p in r) + pad for r in rows))
    height = head + full.size[1] + sum(hh + pad + head for hh in row_h)
    out = Image.new('RGB', (width, height), (10, 16, 24))
    dr = ImageDraw.Draw(out)
    dr.text((4, 3), '%s  %dx%d  full frame' % (label, w, h), fill=(255, 243, 208))
    out.paste(full, (0, head))
    y = head + full.size[1] + pad
    for r, hh in zip(rows, row_h):
        x = 0
        for name, p in r:
            out.paste(p, (x, y + head))
            dr.text((x + 4, y + 2), '%s edge' % name, fill=(255, 243, 208))
            x += p.size[0] + pad
        y += hh + pad + head
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site', nargs='?')
    ap.add_argument('section', nargs='?')
    ap.add_argument('--file', default='')
    ap.add_argument('--out', default='')
    a = ap.parse_args()
    if a.file:
        path, label, out = a.file, os.path.basename(a.file), a.out or '/tmp/crop-file.jpg'
    elif a.site and a.section:
        path = os.path.join(ROOT, 'sites', a.site, 'banners', '%s.webp' % a.section)
        label = '%s/%s' % (a.site, a.section)
        out = a.out or '/tmp/crop-%s-%s.jpg' % (a.site, a.section)
    else:
        ap.error('give a site and a section, or --file')
    if not os.path.exists(path):
        print('no such banner: %s' % path, file=sys.stderr)
        return 1
    im = Image.open(path).convert('RGB')
    sheet(im, label).save(out, 'JPEG', quality=90)
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
