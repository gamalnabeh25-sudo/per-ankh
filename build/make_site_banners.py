#!/usr/bin/env python3
"""Banners for a site's sections: the site-family card wherever there is no photo.

One server for the whole run instead of one per card, and the record in
data/sites/photos-<id>.json is what the page's «الصور» line and «مصادر الصور» read.

    python3 build/make_site_banners.py 02-sqarh [03-dhshwr ...]
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_placeholder_banner as mpb  # noqa: E402

ROOT = mpb.ROOT


def ensure_record(sid):
    path = "%s/data/sites/photos-%s.json" % (ROOT, sid)
    if os.path.exists(path):
        d = json.load(open(path, encoding="utf-8"))
    else:
        d = {"schema": "per-ankh/site-photos/1", "site_id": sid,
             "photos": [], "temporary": [], "rejected": []}
    d.setdefault("photos", [])
    d.setdefault("temporary", [])
    d.setdefault("rejected", [])
    return path, d


def main(sids):
    for sid in sids:
        rec = json.load(open("%s/data/sites/%s.json" % (ROOT, sid), encoding="utf-8"))
        out_dir = "%s/sites/%s/banners" % (ROOT, sid)
        os.makedirs(out_dir, exist_ok=True)
        path, d = ensure_record(sid)
        have = {p["section"] for p in d["photos"]}
        # link lists render as a plain header (no banner), so they get no card
        todo = [(i, s) for i, s in enumerate(rec["sections"], 1)
                if s["id"] not in have and s.get("kind") != "links"]
        if not todo:
            print("%s: every section has a photo, nothing to draw" % sid)
            continue
        srv = subprocess.Popen([sys.executable, "-m", "http.server", "8041"], cwd=ROOT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.2)
        try:
            for i, sec in todo:
                num = str(i)          # Latin digits, the way the model page's cards number them
                src = os.path.join(ROOT, "_ph_%s.html" % sec["id"])
                open(src, "w", encoding="utf-8").write(mpb.html_for(num))
                png = "/tmp/ph_%s_%s.png" % (sid, sec["id"])
                mpb.shoot(src, png)
                mpb.write_sizes(png, out_dir, sec["id"])
                print("  %s %s (#%s)" % (sid, sec["id"], num))
        finally:
            srv.terminate()
        def _sid(x):          # older records hold {"section": ...} dicts, newer ones hold ids
            return x.get("section") if isinstance(x, dict) else x
        d["temporary"] = sorted({_sid(x) for x in d["temporary"] if _sid(x)} | {s["id"] for _, s in todo})
        json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("%s: %d cards, %d real photos -> %s" % (sid, len(todo), len(d["photos"]), path))


if __name__ == "__main__":
    main(sys.argv[1:])
