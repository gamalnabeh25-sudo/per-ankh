"""Section banners from REAL photographs (Giza) — exact 1000x667 cover crop.

Rule (data/sites/photos-01-hdbh-algyzh.json): no photo is used unless a described
visual marker was checked by eye on the monument itself. The Commons filename is
not evidence.

Crop: from the full-resolution original, never from a thumbnail. Target 1000x667
(3:2). The crop offset is per image ("focus": [x, y], 0..1) so the monument stays
centred; the box used is written back into the data so the crop can be reviewed.
Sections with no verified photo keep no banner and are listed under "temporary"
as `temporary — awaiting real photo`.
"""
import json, os
from PIL import Image

ROOT = "/tmp/pa"
DATA = os.path.join(ROOT, "data/sites/photos-01-hdbh-algyzh.json")
OUT = os.path.join(ROOT, "sites/01-hdbh-algyzh/banners")
W, H = 1000, 667
WIDTHS = [1000, 720, 400]

def crop_box(sw, sh, fx, fy):
    A = W / H
    if sw / sh > A:
        cw, ch = round(sh * A), sh
        x, y = round((sw - cw) * fx), 0
    else:
        cw, ch = sw, round(sw / A)
        x, y = 0, round((sh - ch) * fy)
    return x, y, cw, ch

def main():
    d = json.load(open(DATA, encoding="utf-8"))
    for p in d["photos"]:
        src = p.get("src_full") or p["src"]
        im = Image.open(src).convert("RGB")
        sw, sh = im.size
        fx, fy = p.get("focus", (0.5, 0.5))
        x, y, cw, ch = crop_box(sw, sh, fx, fy)
        box = im.crop((x, y, x + cw, y + ch)).resize((W, H), Image.LANCZOS)
        base = os.path.join(OUT, p["section"])
        box.save(base + ".webp", "WEBP", quality=88, method=6)
        for w in WIDTHS:
            box.resize((w, round(H * w / W)), Image.LANCZOS).save(
                "%s.%d.webp" % (base, w), "WEBP", quality=88, method=6)
        p["crop"] = {"source": [sw, sh], "source_aspect": round(sw / sh, 3),
                     "focus": [fx, fy], "box": [x, y, cw, ch], "out": [W, H]}
        print("%-9s %dx%d (%.3f) -> box %s -> %dx%d  %s" % (
            p["section"], sw, sh, sw / sh, [x, y, cw, ch], W, H, p["license"]))
    json.dump(d, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for t in d["temporary"]:
        print("%-9s NO BANNER  %s" % (t["section"], t["marker"]))
    print("real photos: %d / temporary: %d" % (len(d["photos"]), len(d["temporary"])))

main()
