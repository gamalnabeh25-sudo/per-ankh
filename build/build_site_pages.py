#!/usr/bin/env python3
"""One site page, end to end, from what is documented: data -> banners -> page.

    python3 build/build_site_pages.py 02-sqarh 03-dhshwr

Steps, each idempotent, in the order the page needs them:
  1. data/sites/<id>.json from the page's own documented content
     (make_site_data_pages.py);
  2. the written «الأهمية» and «أبرز الآثار» sections folded in
     (apply_site_content.py) and the link lists pushed down to close the page;
  3. a site-family banner card for every section with no photo
     (make_site_banners.py);
  4. the page itself (render_site.py).
"""
import json
import os
import re
import sys
import html as H

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

import make_site_data_pages as data  # noqa: E402
import make_site_banners as banners  # noqa: E402
import apply_site_content as content  # noqa: E402
import render_site  # noqa: E402

LINK_SECTIONS = ("kings",)


# Monument names that carry a word we do not use on its own: the scholarly name first,
# the name people know between brackets, so neither the visitor nor the rule loses.
NAME_FIX = [
    ("مصطبة شبسكاف (المعروفة بـ«مصطبة فرعون»)", "مصطبة فرعون (شبسكاف)"),
    ("مصطبة شبسكاف، المعروفة بـ«مصطبة فرعون»", "مصطبة فرعون"),
]


def fix_names(obj):
    """Idempotent: collapse our own expansion back first, then expand once."""
    if isinstance(obj, str):
        for full, short in NAME_FIX:
            obj = obj.replace(full, short)
        obj = obj.replace("مصطبة فرعون (شبسكاف)", "مصطبة شبسكاف (المعروفة بـ«مصطبة فرعون»)")
        return obj.replace("مصطبة فرعون", "مصطبة شبسكاف، المعروفة بـ«مصطبة فرعون»")
    if isinstance(obj, list):
        return [fix_names(x) for x in obj]
    if isinstance(obj, dict):
        return {k: fix_names(v) for k, v in obj.items()}
    return obj


def reorder(rec):
    """Content first, then the photo panel, then the written sections, then the link
    lists, with «من يخصّه من الملوك» closing the page the way the model page does."""
    def rank(s):
        if s["id"] == "kings":
            return 4
        if s.get("kind") == "links":
            return 3
        if s["id"] == "photos":
            return 1
        if s["id"] in ("highlights", "importance"):
            return 2
        return 0
    rec["sections"] = sorted(rec["sections"], key=rank)
    return rec


def stats(sid, page, rec):
    txt = re.sub(r"<script.*?</script>", " ", page, flags=re.S)
    txt = re.sub(r"<style.*?</style>", " ", txt, flags=re.S)
    body = txt[txt.find("<article>"):]
    toks = re.findall(r"[\u0621-\u064A]+", H.unescape(re.sub(r"<[^>]+>", " ", body)))
    words = len(toks)
    ph = "%s/data/sites/photos-%s.json" % (ROOT, sid)
    d = json.load(open(ph, encoding="utf-8")) if os.path.exists(ph) else {"photos": [], "temporary": []}
    return {"sections": len(rec["sections"]), "words": words, "bytes": len(page),
            "real": len(d.get("photos") or []), "placeholder": len(d.get("temporary") or [])}


def one(sid, legacy, batch):
    rec = data.build(sid, legacy)
    json.dump(rec, open("%s/data/sites/%s.json" % (ROOT, sid), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    content.apply(sid, batch)
    rec = json.load(open("%s/data/sites/%s.json" % (ROOT, sid), encoding="utf-8"))
    rec = fix_names(reorder(rec))
    json.dump(rec, open("%s/data/sites/%s.json" % (ROOT, sid), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    banners.main([sid])
    page = render_site.build(rec)
    open("%s/sites/%s/index.html" % (ROOT, sid), "w", encoding="utf-8").write(page)
    s = stats(sid, page, rec)
    print("%s: %d sections | %d words | %d KB | photos %d real / %d card"
          % (sid, s["sections"], s["words"], round(s["bytes"] / 1024), s["real"], s["placeholder"]))
    return s


if __name__ == "__main__":
    legacy = json.load(open(data.LEGACY, encoding="utf-8"))["sites"]
    batch = json.load(open(content.DEFAULT_CONTENT, encoding="utf-8"))
    for sid in sys.argv[1:]:
        one(sid, legacy, batch)
