#!/usr/bin/env python3
"""Bring the photo banners onto one shelf — conservatively, in one direction only.

The rule (main, 15 Dec): a real photograph is allowed to be a sunset. What is not
allowed is a picture so dark it reads as a different page, or a colour that screams
next to a quiet one. So:

  * never darken. A bright photo stays bright.
  * lift only a very dark banner: mean luminance below 110 comes up to at most 120,
    by adding one constant to every channel, so the picture's own gradient and
    contrast are untouched.
  * saturation: cut only above 140, down to 140. Never raise it.
  * banners listed in EXCLUDE keep their own nature (a dark museum shot is not a
    defect), and are left out of the pass.

    python3 build/tone_photos.py --dry-run      # what it would change, measured
    python3 build/tone_photos.py               # rewrite the banner files in place
"""
import argparse
import json
import glob
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFT_BELOW, LIFT_TO = 110.0, 120.0
SAT_MAX = 140.0
EXCLUDE = {("01-hdbh-algyzh", "ptah")}      # a dark museum photograph, left as it is


def stats(im):
    a = np.asarray(im.convert("RGB"), dtype=float)
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    hsv = np.asarray(im.convert("HSV"), dtype=float)
    return float(L.mean()), float(hsv[..., 1].mean())


def tone(im):
    """Return the toned image and what was done to it."""
    L0, S0 = stats(im)
    out = im.convert("RGB")
    note = []
    if L0 < LIFT_BELOW:
        a = np.asarray(out, dtype=float)
        k = 0.0
        while k < 60:                       # never clip more than 1% of the pixels
            cand = np.clip(a + k, 0, 255)
            if (cand >= 254.5).mean() > 0.01:
                break
            if stats(Image.fromarray(cand.astype(np.uint8)))[0] >= min(LIFT_TO, L0 + 30):
                break
            k += 2.0
        out = Image.fromarray(np.clip(a + k, 0, 255).astype(np.uint8))
        note.append("lift +%d" % k)
    if S0 > SAT_MAX:
        hsv = np.asarray(out.convert("HSV"), dtype=float)
        hsv[..., 1] = np.minimum(hsv[..., 1], SAT_MAX)
        out = Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB")
        note.append("sat %d->%d" % (S0, SAT_MAX))
    return out, note, (L0, S0), stats(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    changed = 0
    for rec_path in sorted(glob.glob(os.path.join(ROOT, "data/sites/photos-*.json"))):
        rec = json.load(open(rec_path, encoding="utf-8"))
        sid = rec["site_id"]
        for p in rec.get("photos", []):
            sec = p["section"]
            if (sid, sec) in EXCLUDE:
                print("%-16s %-10s excluded" % (sid, sec))
                continue
            f = os.path.join(ROOT, "sites/%s/banners/%s.webp" % (sid, sec))
            if not os.path.exists(f):
                continue
            im = Image.open(f).convert("RGB")
            out, note, before, after = tone(im)
            if note:
                changed += 1
                print("%-16s %-10s %s  L %.1f->%.1f  S %.1f->%.1f"
                      % (sid, sec, ",".join(note), before[0], after[0], before[1], after[1]))
                if not a.dry_run:
                    out.save(f, "WEBP", quality=88, method=6)
                    for w in (1000, 720, 400):
                        out.resize((w, round(out.height * w / out.width)), Image.LANCZOS).save(
                            f.replace(".webp", ".%d.webp" % w), "WEBP", quality=88, method=6)
    print("%d banner(s) %s" % (changed, "would change" if a.dry_run else "changed"))


if __name__ == "__main__":
    main()
