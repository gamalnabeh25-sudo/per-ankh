#!/usr/bin/env python3
"""Turn a Commons file that the site's own galleries do not carry into a section banner.

The gallery route (use_gallery_photo.py) needs the picture to be in /gallery/. Most
sections have no gallery at all, so this is the second route: a free-licence Commons
file, checked by the eye, cropped to the banner frame, and recorded with its author,
licence and file page. The original is kept untouched in banners/src/.

    python3 build/use_commons_photo.py --site 07-bny-hsn --section site \
        --file /tmp/cand/bh_site_a.jpg --title "File:BeniHassan002.jpg" \
        --author "Kurohito" --license "CC BY-SA 3.0" \
        --page "https://commons.wikimedia.org/wiki/File:BeniHassan002.jpg" \
        --note "..." --focus 0.5,0.42

    # explicit crop box in source pixels (use it when the frame must dodge something,
    # e.g. a burned-in date stamp in a corner)
    ... --box 42,0,1797,1170

Writes sites/<id>/banners/<section>.webp (+ .1000/.720/.400), keeps the original at
sites/<id>/banners/src/<section>.jpg, and rewrites the section's record in
data/sites/photos-<id>.json.
"""
import argparse
import json
import os
import shutil
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def default_verified():
    """The day the banner was looked at, in the same wording the older records use."""
    import datetime
    t = datetime.date.today()
    return "بالعين %s %s %s" % (str(t.day).translate(AR_DIGITS),
                                AR_MONTHS[t.month - 1], str(t.year).translate(AR_DIGITS))
W, H = 1000, 667


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--section", required=True)
    ap.add_argument("--file", required=True, help="local jpg/png of the Commons original")
    ap.add_argument("--title", required=True)
    ap.add_argument("--author", required=True)
    ap.add_argument("--license", required=True)
    ap.add_argument("--page", required=True)
    ap.add_argument("--note", required=True, help="what the eye confirmed, in Arabic")
    ap.add_argument("--focus", default="")
    ap.add_argument("--box", default="", help="x0,y0,x1,y1 in source pixels")
    ap.add_argument("--verified", default="", help="when the eye check happened, Arabic")
    ap.add_argument("--zoom", type=float, default=0.0, help="crop a centred fraction of the frame, e.g. 0.72")
    a = ap.parse_args()

    im = Image.open(a.file).convert("RGB")
    sw, sh = im.size
    if a.box:
        x0, y0, x1, y1 = (int(v) for v in a.box.split(","))
        # The box is in the pixels of the file passed in --file, which is usually a
        # thumbnail, not the original's dimensions. A box past the edge used to be
        # cropped with black padding and shipped: one banner came out three quarters
        # black that way. Refuse it and say what the file actually measures.
        if x0 < 0 or y0 < 0 or x1 > sw or y1 > sh:
            sys.exit("box %s runs outside %s (%dx%d) - give the box in this file's own "
                     "pixels, or fetch a bigger copy" % (a.box, a.file, sw, sh))
        cw, ch = x1 - x0, y1 - y0
    else:
        if a.zoom:
            cw, ch = int(sw * a.zoom), int(sh * a.zoom)
        else:
            ar = W / H
            if sw / sh > ar:
                cw, ch = int(sh * ar), sh
            else:
                cw, ch = sw, int(sw / ar)
        cx, cy = (tuple(float(v) for v in a.focus.split(",")) if a.focus else (0.5, 0.5))
        x0 = max(0, min(sw - cw, int(cx * sw - cw / 2)))
        y0 = max(0, min(sh - ch, int(cy * sh - ch / 2)))
    # keep the frame's aspect: trim the long side of the box, centred
    ar = W / H
    if cw / ch > ar:
        nw = int(ch * ar)
        x0 += (cw - nw) // 2
        cw = nw
    else:
        nh = int(cw / ar)
        y0 += (ch - nh) // 2
        ch = nh
    out = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)

    d = "%s/sites/%s/banners" % (ROOT, a.site)
    os.makedirs(d + "/src", exist_ok=True)
    shutil.copyfile(a.file, "%s/src/%s.jpg" % (d, a.section))
    base = os.path.join(d, a.section)
    out.save(base + ".webp", "WEBP", quality=88, method=6)
    for w in (1000, 720, 400):
        out.resize((w, round(H * w / W)), Image.LANCZOS).save("%s.%d.webp" % (base, w), "WEBP", quality=88, method=6)

    path = "%s/data/sites/photos-%s.json" % (ROOT, a.site)
    rec = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {
        "schema": "per-ankh/site-photos/1", "site_id": a.site, "photos": [], "temporary": [], "rejected": []}
    for k in ("photos", "temporary", "rejected"):
        rec.setdefault(k, [])
    rec["photos"] = [p for p in rec["photos"] if p["section"] != a.section]
    rec["photos"].append({
        "section": a.section,
        "title": a.title,
        "author": a.author,
        "license": a.license,
        "page": a.page,
        "src": "/sites/%s/banners/%s.webp" % (a.site, a.section),
        "src_size": [W, H],
        "src_full": "sites/%s/banners/src/%s.jpg" % (a.site, a.section),
        "marker_ar": a.note,
        "verified": a.verified or default_verified(),
        "crop": {"source": a.title, "source_size": [sw, sh], "box": [x0, y0, x0 + cw, y0 + ch], "out": [W, H]},
    })
    rec["temporary"] = [s for s in rec["temporary"] if s != a.section]
    json.dump(rec, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%s %-18s <- %-40s %dx%d box %s -> %dx%d" % (a.site, a.section, a.title[:40], sw, sh, (x0, y0, cw, ch), W, H))


if __name__ == "__main__":
    main()
