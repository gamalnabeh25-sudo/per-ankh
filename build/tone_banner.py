#!/usr/bin/env python3
"""Turn a museum photo on a light studio backdrop into a banner for a dark page.

The photo is not retouched: the statue keeps its own colour, the light studio
backdrop is re-toned into the section's own dark navy (keeping its shading and
its cast shadow), and the frame edges dissolve into the card colour instead of
ending on a line. The original file stays in the repo untouched.

    python3 build/tone_banner.py --in sites/01-hdbh-algyzh/banners/src/ptah.jpg \
        --out sites/01-hdbh-algyzh/banners/ptah.webp --w 1000 --h 667
"""
import argparse
import numpy as np
from PIL import Image, ImageFilter

CARD = np.array([0x08, 0x13, 0x1F], float) / 255.0   # --ink-800, the card behind the banner
TOP  = np.array([0x18, 0x33, 0x4C], float) / 255.0   # the lit end of the dark backdrop


def tone(src_path, w, h, sat_min=0.13, sat_boost=1.30, shadow=0.55,
         feather_top=80, feather_bottom=40, feather_side=110):
    src = Image.open(src_path).convert("RGB")
    W, H = src.size
    # 1. the whole subject at frame height, the photo's own edge column extended sideways
    col = src.crop((2, 0, 3, H)).resize((w, h), Image.LANCZOS)
    stat = src.resize((round(w / 2), h), Image.LANCZOS)
    m = Image.new("L", stat.size, 0)
    px = m.load()
    F = 70
    for x in range(stat.size[0]):
        a = 255 if F <= x <= stat.size[0] - F else (int(255 * x / F) if x < F else int(255 * (stat.size[0] - x) / F))
        for y in range(h):
            px[x, y] = a
    comp = col.copy()
    comp.paste(stat, ((w - stat.size[0]) // 2, 0), m)
    a = np.asarray(comp, float) / 255.0

    # 2. the subject is the only saturated thing in the frame
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    raw = ((sat > sat_min) & (mx > 0.045)).astype(np.uint8) * 255
    mi = Image.fromarray(raw).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(5))
    mk = np.asarray(mi.filter(ImageFilter.GaussianBlur(1.6)), float) / 255.0

    # 3. the light backdrop becomes a dark one, keeping its own light and shadow
    L = a @ np.array([0.2126, 0.7152, 0.0722])
    lo, hi = np.percentile(L, 2), np.percentile(L, 99.5)
    Ln = np.clip((L - lo) / max(hi - lo, 1e-6), 0, 1) ** 1.05
    bg = CARD[None, None, :] + (TOP - CARD)[None, None, :] * Ln[..., None]
    sh = np.clip((0.30 - L) / 0.30, 0, 1)[..., None]
    bg = bg * (1 - shadow * sh) + CARD[None, None, :] * (shadow * sh)

    # 4. the subject keeps its colour, a little more saturated rather than lighter
    st = np.clip(L[..., None] + (a - L[..., None]) * sat_boost, 0, 1)
    out = st * mk[..., None] + bg * (1 - mk[..., None])

    # 5. dissolve into the card
    hh, ww, _ = out.shape
    yy, xx = np.arange(hh)[:, None], np.arange(ww)[None, :]

    def sm(t):
        t = np.clip(t, 0, 1)
        return t * t * (3 - 2 * t)

    f = (np.minimum(sm(yy / feather_top), sm((hh - 1 - yy) / feather_bottom)) *
         np.minimum(sm(xx / feather_side), sm((ww - 1 - xx) / feather_side)))[..., None]
    return Image.fromarray(((out * f + CARD[None, None, :] * (1 - f)) * 255).round().astype(np.uint8))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", dest="out", required=True)
    ap.add_argument("--w", type=int, default=1000)
    ap.add_argument("--h", type=int, default=667)
    a = ap.parse_args()
    img = tone(a.src, a.w, a.h)
    img.save(a.out, "WEBP", quality=88, method=6)
    print("wrote", a.out, img.size)
