#!/usr/bin/env python3
"""Turn a photo the site already shows in /gallery/ into a section banner.

The gallery record carries the author, the licence and the Commons file page, so the
credit line needs no new lookup; what it cannot carry is whether the picture is fit
to sit under a section title. That stays a look with the eye, recorded in `marker_ar`.

    python3 build/use_gallery_photo.py 02-sqarh s1 zwsr-03 [--focus cx,cy] [--note "..."]

Writes sites/<id>/banners/<section>.webp (+ 1000/720/400) at exactly the size the
card banner renders, and adds the photo to data/sites/photos-<id>.json.
"""
import argparse
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAL = ROOT + "/gallery/assets/gallery"
W, H = 1000, 667


def gallery_item(monument, item_id):
    d = json.load(open("%s/%s.json" % (GAL, monument), encoding="utf-8"))
    for it in d["items"]:
        if it["id"] == item_id:
            return it
    raise SystemExit("no %s in %s" % (item_id, monument))


def main(site, section, monument, item_id, focus=None, note="", title=""):
    it = gallery_item(monument, item_id)
    src = os.path.join(ROOT, it["file"].replace("assets/gallery/", "gallery/assets/gallery/"))
    im = Image.open(src).convert("RGB")
    sw, sh = im.size
    # crop to the banner's aspect around the focus point (default: centre), then resize
    ar = W / H
    if sw / sh > ar:                      # too wide: cut the sides
        cw, ch = int(sh * ar), sh
    else:                                 # too tall: cut top and bottom
        cw, ch = sw, int(sw / ar)
    cx, cy = (focus or (0.5, 0.5))
    x = max(0, min(sw - cw, int(cx * sw - cw / 2)))
    y = max(0, min(sh - ch, int(cy * sh - ch / 2)))
    out = im.crop((x, y, x + cw, y + ch)).resize((W, H), Image.LANCZOS)
    d = "%s/sites/%s/banners" % (ROOT, site)
    os.makedirs(d, exist_ok=True)
    base = os.path.join(d, section)
    out.save(base + ".webp", "WEBP", quality=88, method=6)
    for w in (1000, 720, 400):
        out.resize((w, round(H * w / W)), Image.LANCZOS).save("%s.%d.webp" % (base, w), "WEBP", quality=88, method=6)

    path = "%s/data/sites/photos-%s.json" % (ROOT, site)
    rec = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {
        "schema": "per-ankh/site-photos/1", "site_id": site, "photos": [], "temporary": [], "rejected": []}
    rec.setdefault("photos", [])
    rec.setdefault("temporary", [])
    rec.setdefault("rejected", [])
    rec["photos"] = [p for p in rec["photos"] if p["section"] != section]
    rec["photos"].append({
        "section": section,
        "title": title or it.get("title", ""),
        "author": it.get("artist", ""),
        "license": it.get("lic", ""),
        "page": it.get("source", ""),
        "src": "/sites/%s/banners/%s.webp" % (site, section),
        "src_size": [W, H],
        "src_full": it.get("file", ""),
        "marker_ar": note,
        "verified": "بالعين ١٥ ديسمبر ٢٠٢٦",
        "crop": {"source": it["id"], "source_size": [sw, sh], "box": [x, y, x + cw, y + ch], "out": [W, H]},
    })
    rec["temporary"] = [s for s in rec["temporary"] if s != section]
    json.dump(rec, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%s %s <- %s %sx%s box %s -> %dx%d" % (site, section, item_id, sw, sh, (x, y, x + cw, y + ch), W, H))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("site")
    ap.add_argument("section")
    ap.add_argument("monument")
    ap.add_argument("item")
    ap.add_argument("--focus", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    f = tuple(float(x) for x in a.focus.split(",")) if a.focus else None
    main(a.site, a.section, a.monument, a.item, f, a.note, a.title)
