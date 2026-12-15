#!/usr/bin/env python3
"""Fold the written sections from the content batch into a site's data file.

The content file (sites-17-content) carries, per site: a short description and two
sections, «الأهمية» and «أبرز الآثار والشواهد بالموقع», each with the verbatim quotes
it was written from. The page reads data/sites/<id>.json, so this maps one into the
other and changes nothing else in the record.

- parts   -> blocks[].paras[].t, with refs pointing at a sources[] entry
- items   -> items[] {name, line, refs}
- source/sources -> one sources[] entry per distinct work and page range
- quotes  -> kept verbatim on the section as `evidence`, not rendered

    python3 build/apply_site_content.py [--content FILE] [slug ...]
"""
import argparse
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CONTENT = "/downloads/sites-17-content-145e6fca.json"
DEFAULT_SLUGS = ["01-hdbh-algyzh", "07-bny-hsn"]
# the order the sections are read in on the page, taken from the shape the user sent
ORDER = [("s7", "highlights"), ("s6", "importance")]
ID_NAME = {"s6": "importance", "s7": "highlights"}


def source_line(src):
    """One sources[] entry, in the same shape the pages already use."""
    cit = "%s، %s، ص%s" % (src["author"], src["work"], src["printed_page"])
    bits = []
    if src.get("edition"):
        bits.append(src["edition"].split("—")[0].strip())
    if src.get("file_page") and src["file_page"] != src["printed_page"]:
        bits.append("صورة الملف %s" % src["file_page"])
    if src.get("offset") not in (None, 0):
        bits.append("إزاحة %s" % src["offset"])
    # no URL: the batch cites the printed page, and a made-up link is worse than none
    return {"lang": "arabic", "cit": cit, "meta": "، ".join(bits), "url": ""}


def add_source(rec, src):
    """Reuse an entry with the same work and page range, else append a new one."""
    line = source_line(src)
    for s in rec["sources"]:
        if s["cit"] == line["cit"]:
            return s["n"]
    n = max(s["n"] for s in rec["sources"]) + 1
    rec["sources"].append(dict(n=n, **line))
    return n


def build_sections(rec, site):
    made = []
    for cid, new_id in ORDER:
        sec = next((s for s in site["sections"] if s["id"] == cid), None)
        if not sec:
            continue
        srcs = sec.get("sources") or ([sec["source"]] if sec.get("source") else [])
        refs = [add_source(rec, s) for s in srcs]
        out = {"id": new_id, "title": sec["title"], "badge": sec.get("badge", "موثّق")}
        if sec.get("parts"):
            out["blocks"] = [{"paras": [{"t": p, "refs": refs} for p in sec["parts"]]}]
        if sec.get("items"):
            out["items"] = [{"name": it["name"], "line": it["line"], "refs": refs} for it in sec["items"]]
        if sec.get("quotes"):
            out["evidence"] = {"quotes": sec["quotes"],
                               "checked_on_image": sec.get("checked_on_image", False),
                               "note": "الاقتباسات اللي اتكتب منها القسم، محفوظة للمراجعة ومش معروضة على الصفحة."}
        made.append(out)
    return made


def apply(slug, content):
    path = "%s/data/sites/%s.json" % (ROOT, slug)
    rec = json.load(open(path, encoding="utf-8"))
    site = next((s for s in content["sites"] if s["slug"] == slug), None)
    if site is None:
        raise SystemExit("مفيش سجل للموقع %s في ملف المحتوى" % slug)
    new = build_sections(rec, site)
    ids = [s["id"] for s in rec["sections"]]
    for sec in new:
        if sec["id"] in ids:                       # re-run: replace, don't duplicate
            rec["sections"][ids.index(sec["id"])] = sec
        else:
            at = ids.index("kings") if "kings" in ids else len(rec["sections"])
            rec["sections"].insert(at, sec)
            ids.insert(at, sec["id"])
    rec["card_line"] = site["description_short"]
    json.dump(rec, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%s: %d sections now (%s)" % (slug, len(rec["sections"]), ", ".join(s["id"] for s in new)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--content", default=DEFAULT_CONTENT)
    ap.add_argument("slugs", nargs="*", default=DEFAULT_SLUGS)
    a = ap.parse_args()
    content = json.load(open(a.content, encoding="utf-8"))
    for slug in a.slugs:
        apply(slug, content)
