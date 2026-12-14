#!/usr/bin/env python3
"""Build data/sites/index.json, the record the /sites/ cards are rendered from.

Every field is read out of the site's own page or its data file; nothing is written
here. `line_ar` is the location and period the page already states, joined with a dot,
because a card needs one short line and that line is already documented.

    python3 build/make_site_index.py
"""
import glob
import html as H
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fact(page, label):
    m = re.search(r"<b>%s</b>\s*<span>([^<]*)</span>" % re.escape(label), page)
    return H.unescape(m.group(1)).strip() if m else ""


def one(page, pat):
    m = re.search(pat, page, re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""


def main():
    out = []
    for path in sorted(glob.glob(ROOT + "/sites/*/index.html")):
        sid = path.split("/")[-2]
        page = open(path, encoding="utf-8").read()
        rec = {"id": sid, "url": "/sites/%s/" % sid,
               "title_ar": one(page, r"<h1[^>]*>(.*?)</h1>"),
               "title_en": fact(page, "الاسم بالإنجليزية"),
               "where_ar": fact(page, "الموقع"),
               "period_ar": fact(page, "الفترة"),
               "desc_ar": (re.search(r'<meta name="description" content="([^"]*)"', page) or [None, ""])[1]}
        line = " · ".join([x for x in (rec["where_ar"], rec["period_ar"]) if x])
        rec["line_ar"] = line
        rec["line_source"] = "من صفحة الموقع نفسها: الموقع · الفترة"
        data = ROOT + "/data/sites/%s.json" % sid
        if os.path.exists(data):
            d = json.load(open(data, encoding="utf-8"))
            rec["sections"] = len(d.get("sections", []))
            rec["built_from_data"] = True
        else:
            rec["sections"] = 0
            rec["built_from_data"] = False
        out.append(rec)
    os.makedirs(ROOT + "/data/sites", exist_ok=True)
    with open(ROOT + "/data/sites/index.json", "w", encoding="utf-8") as f:
        json.dump({"schema": "site-index/1", "count": len(out), "sites": out},
                  f, ensure_ascii=False, indent=1)
    print("%d sites -> data/sites/index.json" % len(out))
    missing = [r["id"] for r in out if not (r["title_ar"] and r["title_en"] and r["line_ar"])]
    print("ناقص حقل:", missing or "مفيش")


if __name__ == "__main__":
    main()
