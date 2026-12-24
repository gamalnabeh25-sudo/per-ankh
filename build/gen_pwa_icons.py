#!/usr/bin/env python3
"""Render the PWA icons from one ankh drawing, so all three proposals are the same mark.

Three proposals, one per background:
  A  gold ankh on the site's own background (#071321) with a thin gold ring  <- default
  B  pale ankh on the panel colour (#10263b) with the site's gold->teal bar at the foot
  C  the mark inverted: the dark background colour as the ankh, on a gold field

Each is written at 512 and 192, and again as a maskable pair where the mark sits inside
the 80% safe circle (Android crops maskable icons to whatever shape the launcher uses).

Usage:  python3 build/gen_pwa_icons.py
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'pwa')
S = 4  # supersampling factor

BG = (7, 19, 33)
PANEL = (16, 38, 59)
GOLD = (216, 181, 107)
GOLD2 = (242, 220, 160)
TEAL = (131, 214, 206)


def draw_ankh(img, color, scale=1.0):
    """The mark: a loop, a crossbar and a stem, in the site's own proportions."""
    d = ImageDraw.Draw(img)
    W, H = img.size
    cx, cy = W / 2, H / 2
    u = min(W, H) * scale
    lw = max(1, int(u * 0.075))
    # loop
    rx, ry = u * 0.155, u * 0.175
    lc = (cx, cy - u * 0.205)
    d.ellipse([lc[0] - rx, lc[1] - ry, lc[0] + rx, lc[1] + ry], outline=color, width=lw)
    # crossbar
    bar_y = cy - u * 0.005
    d.rounded_rectangle([cx - u * 0.255, bar_y - u * 0.035, cx + u * 0.255, bar_y + u * 0.035],
                        radius=u * 0.035, fill=color)
    # stem
    d.rounded_rectangle([cx - u * 0.0375, bar_y + u * 0.02, cx + u * 0.0375, cy + u * 0.355],
                        radius=u * 0.0375, fill=color)


def ring(img, color, width_frac=0.014):
    d = ImageDraw.Draw(img)
    W, H = img.size
    m = min(W, H) * 0.035
    w = max(1, int(min(W, H) * width_frac))
    d.ellipse([m, m, W - m, H - m], outline=color, width=w)


def gradient_bar(img, height_frac=0.055):
    W, H = img.size
    h = int(H * height_frac)
    bar = Image.new('RGB', (W, h))
    px = bar.load()
    for x in range(W):
        t = x / max(1, W - 1)
        # gold -> teal -> gold, the same three stops the page topline uses
        if t < 0.5:
            k = t / 0.5
            c = tuple(int(GOLD[i] + (TEAL[i] - GOLD[i]) * k) for i in range(3))
        else:
            k = (t - 0.5) / 0.5
            c = tuple(int(TEAL[i] + (GOLD[i] - TEAL[i]) * k) for i in range(3))
        for y in range(h):
            px[x, y] = c
    img.paste(bar, (0, H - h))


def render(kind, size, maskable=False):
    W = size * S
    img = Image.new('RGB', (W, W), BG)
    if kind == 'A':
        draw_ankh(img, GOLD, scale=0.78 if maskable else 0.92)
        if not maskable:
            ring(img, (216, 181, 107), 0.010)
    elif kind == 'B':
        img = Image.new('RGB', (W, W), PANEL)
        draw_ankh(img, GOLD2, scale=0.78 if maskable else 0.92)
        gradient_bar(img)
    else:  # C
        img = Image.new('RGB', (W, W), GOLD)
        draw_ankh(img, BG, scale=0.78 if maskable else 0.92)
    return img.resize((size, size), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    written = []
    # default proposal A ships as the manifest icons
    render('A', 512).save(os.path.join(OUT, 'icon-512.png'))
    render('A', 192).save(os.path.join(OUT, 'icon-192.png'))
    render('A', 512, maskable=True).save(os.path.join(OUT, 'maskable-512.png'))
    render('A', 192, maskable=True).save(os.path.join(OUT, 'maskable-192.png'))
    written += ['icon-512.png', 'icon-192.png', 'maskable-512.png', 'maskable-192.png']
    # proposals, for the choice
    for kind in ('A', 'B', 'C'):
        for size in (512, 192):
            name = 'proposal-%s-%d.png' % (kind, size)
            render(kind, size).save(os.path.join(OUT, name))
            written.append(name)
    for n in written:
        p = os.path.join(OUT, n)
        print('%-24s %6d bytes' % (n, os.path.getsize(p)))


if __name__ == '__main__':
    main()
