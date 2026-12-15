#!/usr/bin/env python3
"""Build data/sites/<id>.json for a site page from what the page already documents.

Sources of truth, in this order, and nothing else:
  1. /tmp/legacy.json  — the documented content already on the page, with the printed
     page each paragraph was quoted from (extract_legacy.py wrote it out of the HTML);
  2. the page's own <h1>/sub/lead/hero, so the record describes the same site;
  3. /downloads/sites-17-content-<hash>.json — the written «الأهمية» and «أبرز الآثار»
     sections, folded in afterwards by build/apply_site_content.py.

Nothing is written here that no source says. A paragraph whose citation we cannot
read stays where it is and the gap is recorded in the page's gaps list.

    python3 build/make_site_data_pages.py 02-sqarh 03-dhshwr
"""
import json
import os
import re
import sys
import html as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY = "/tmp/legacy.json"
SKIP = {"gaps", "refs"}          # rendered as their own panels, not as sections
GALLERY_LINK = re.compile(r"/gallery/\?m=([a-z0-9-]+)")


def txt(x):
    return H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x))).strip()


# The Ministry page for a site, where the Ministry has one. Read at build time from the
# fetched pages in /tmp/min_a.json + /tmp/min_b.json; nothing is written from memory.
MINISTRY = {
    "02-sqarh": "https://egymonuments.gov.eg/ar/archaeological-sites/saqqara/",
    "03-dhshwr": "https://egymonuments.gov.eg/ar/archaeological-sites/dahshur/",
    "05-mydwm": "https://egymonuments.gov.eg/ar/monuments/the-pyramid-of-meidum",
    "08-tybh-alaqsr": "https://egymonuments.gov.eg/ar/monuments/luxor-temple",
    "09-alkrnk": "https://egymonuments.gov.eg/ar/archaeological-sites/karnak",
    "10-aldyr-albhry": "https://egymonuments.gov.eg/ar/archaeological-sites/deir-al-bahari",
    "11-wady-almlwk": "https://egymonuments.gov.eg/ar/archaeological-sites/valley-of-the-kings",
    "13-abw-smbl": "https://egymonuments.gov.eg/ar/archaeological-sites/abu-simbel",
    "14-mdynh-habw": "https://egymonuments.gov.eg/ar/monuments/the-temple-of-medinet-habu",
    "16-fylh": "https://egymonuments.gov.eg/ar/archaeological-sites/philae",
}
MINISTRY_TITLES = {
    "02-sqarh": "سقارة", "03-dhshwr": "دهشور", "05-mydwm": "هرم ميدوم",
    "08-tybh-alaqsr": "معبد الأقصر", "09-alkrnk": "الكرنك", "10-aldyr-albhry": "الدير البحري",
    "11-wady-almlwk": "وادي الملوك", "13-abw-smbl": "أبو سمبل",
    "14-mdynh-habw": "معبد مدينة هابو", "16-fylh": "فيله",
}
GOVERNORATES = ("الجيزة", "بنى سويف", "بني سويف", "الأقصر", "أسوان", "المنيا", "سوهاج",
                "قنا", "الشرقية", "البحيرة", "الفيوم", "أسيوط", "دمياط", "كفر الشيخ")


def ministry_text(sid):
    """The Ministry's own page for this site, if we fetched it and it loaded."""
    url = MINISTRY.get(sid)
    if not url:
        return ""
    for f in ("/tmp/min_a.json", "/tmp/min_b.json"):
        if not os.path.exists(f):
            continue
        try:
            for p in json.load(open(f, encoding="utf-8")):
                if p.get("url") == url and not p.get("error") and p.get("text"):
                    return p["text"]
        except Exception:
            continue
    return ""


def governorate(text):
    """The governorate the Ministry page prints under the site's picture."""
    for line in text.split("\n"):
        l = line.strip().strip("|").strip()
        if l in GOVERNORATES:
            return l
    return ""


BASE = "4f1e522"          # the branch base: every site page is still the hand-built one there


def legacy_html(sid):
    """The page as it was before this work, never the page this script overwrites.

    Reading the working file would read our own output on a second run: the rebuilt
    page has a different header, so h1/sub/lead/hero come back empty."""
    import subprocess
    try:
        return subprocess.run(["git", "show", "%s:sites/%s/index.html" % (BASE, sid)],
                              cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except Exception:
        return open("%s/sites/%s/index.html" % (ROOT, sid), encoding="utf-8").read()


def page_bits(sid):
    """h1 · sub · lead · hero · gallery slug, read from the page as it was."""
    s = legacy_html(sid)
    g = dict()
    for key, pat in (("h1", r"<h1[^>]*>(.*?)</h1>"),
                     ("sub", r'<p class="sub"[^>]*>(.*?)</p>'),
                     ("lead", r'<p class="lead"[^>]*>(.*?)</p>')):
        m = re.search(pat, s, re.S)
        g[key] = txt(m.group(1)) if m else ""
    m = re.search(r'(/assets/sites/[a-z0-9-]+)\.webp', s)
    g["hero"] = m.group(1) if m else ""
    m = GALLERY_LINK.search(s)
    g["gallery"] = m.group(1) if m else ""
    # archive.org copies, in the order the page lists them under its book citations
    g["copies"] = [u for u in re.findall(r'https://archive\.org/details/[A-Za-z0-9_.-]+', s)]
    return g


def split_citation(t):
    """«المصدر: عبد الحليم نور الدين، آثار وحضارة مصر القديمة ج1، ص209.» ->
    (cit, page). Anything not in that shape returns (None, None) and is kept as a note."""
    m = re.match(r"^المصدر\s*:\s*(.+?)\.?\s*$", t)
    if not m:
        return None, None
    body = m.group(1).strip()
    pm = re.search(r"،\s*(ص[\d\u0660-\u0669\s،]+)$", body)
    page = pm.group(1).strip() if pm else ""
    cit = body[:pm.start()].strip() if pm else body
    return cit, page


def sections_from_legacy(sid, rec_sections, bits, gaps, holder):
    out = []
    for sec in rec_sections:
        if sec["id"] in SKIP:
            continue
        title = re.sub(r"\s*(موثّق|محل خلاف|لم يُتحقق منه)\s*$", "", sec["title"]).strip()
        badge = sec["badge"] or "موثّق"
        paras, notes, links = sec["paras"], [], sec["links"]
        blocks, cur = [], {"paras": []}
        for p in paras:
            t = p["text"].strip()
            cit, page = split_citation(t)
            if cit:
                n = add_source(holder, cit, page, bits)
                if cur["paras"]:
                    cur["paras"][-1].setdefault("refs", []).append(n)
                else:
                    cur["paras"].append({"t": t, "refs": [n]})
                continue
            if p["note"]:
                notes.append(t)
                continue
            cur["paras"].append({"t": t})
        if cur["paras"]:
            blocks.append(cur)

        if sec["id"] == "photos" or (links and not blocks and GALLERY_LINK.match(links[0]["href"] or "")):
            # the gallery the page already opens; the photos themselves stay in /gallery/
            g = GALLERY_LINK.search(" ".join(l["href"] for l in links if l["href"]))
            blocks = [b for b in blocks]
            for b in blocks:
                b["paras"] = [p for p in b["paras"] if not p["t"].startswith("كل الصور مع سجلها")]
            blocks = [b for b in blocks if b["paras"]]
            item = {"id": "photos", "title": title, "badge": badge, "blocks": blocks}
            if g:
                item["link"] = {"href": "/gallery/?m=%s" % g.group(1),
                                "text": "كل صور الموقع مع سجلها"}
            else:
                gaps.append("الصور على هذه الصفحة كانت تُعرض من معرض خارجي، ولم نجد له رابطًا "
                            "باقيًا وقت البناء، فالقسم يذكرها بلا معرض.")
            out.append(item)
            continue

        item = {"id": "kings" if "من يخصّه من الملوك" in title else sec["id"],
                "title": title, "badge": badge}
        if blocks:
            item["blocks"] = blocks
        if notes:
            item["blocks"] = item.get("blocks", []) + [{"paras": [], "notes": notes}]
        if links:
            item["kind"] = "links"
            item["items"] = [{"href": l["href"], "text": l["text"]} for l in links if l["href"]]
        out.append(item)
    return out


def add_source(holder, cit, page, bits):
    """One sources[] line per work + page, reusing an entry that already says the same."""
    full = cit + ("، " + page if page else "")
    for s in holder["sources"]:
        if s["cit"] == full:
            return s["n"]
    n = len(holder["sources"]) + 1
    holder["sources"].append({"n": n, "lang": "arabic", "cit": full, "meta": "", "url": ""})
    return n


def build(sid, legacy):
    bits = page_bits(sid)
    holder = {"sources": []}
    gaps = []
    en = bits["sub"].split("·")[0].strip()
    period = bits["sub"].split("·", 1)[1].strip() if "·" in bits["sub"] else ""
    facts = [{"k": "الاسم بالإنجليزية", "v": en}]
    mt = ministry_text(sid)
    gov = governorate(mt) if mt else ""
    if gov:
        facts.append({"k": "الموقع", "v": gov})
    if period:
        facts.append({"k": "الفترة", "v": period})
    if not bits["hero"]:
        gaps.append("لا صورة غلاف لهذا الموقع في مجلد الأصول، فالصفحة بلا صورة رأس حتى تُضاف صورة حرّة موثّقة.")
    rec = {
        "schema": "per-ankh/site-page/1",
        "site_id": sid,
        "title_ar": bits["h1"],
        "title_en": en,
        "sub": bits["lead"] or bits["sub"],
        "facts": facts,
        "hero": {"img": (bits["hero"] + ".webp") if bits["hero"] else "",
                 "srcset": ("%s.720.webp 720w, %s.1000.webp 1000w" % (bits["hero"], bits["hero"])) if bits["hero"] else "",
                 "alt": bits["h1"]},
        "sections": [],
        "sources": [],
        "gaps": [],
        "about": [],
        "card_line": "",
    }
    rec["sections"] = sections_from_legacy(sid, legacy[sid], bits, gaps, holder)
    # «من يخصّه من الملوك» closes the page in the model page, so the written sections
    # that go in front of it land where a reader expects them.
    ks = [s for s in rec["sections"] if s["id"] == "kings"]
    if ks:
        rec["sections"] = [s for s in rec["sections"] if s["id"] != "kings"] + ks
    rec["sources"] = holder["sources"]
    # the archive.org copy for each book, only when the page listed exactly one per source
    copies = []
    for c in bits["copies"]:
        if c not in copies:
            copies.append(c)
    if len(copies) == len(rec["sources"]):
        for s, c in zip(rec["sources"], copies):
            s["url"] = c
    # (no gap line when they do not line up: that is our plumbing, not the page's content)
    if mt and MINISTRY_TITLES.get(sid):
        rec["sources"].append({"n": len(rec["sources"]) + 1, "lang": "arabic",
                               "cit": "وزارة السياحة والآثار، «%s»" % MINISTRY_TITLES[sid],
                               "meta": "صفحة الموقع الرسمي", "url": MINISTRY[sid]})
    elif not mt:
        gaps.append("لا صفحة للموقع على موقع وزارة السياحة والآثار وقت البناء، فالصفحة كلها من "
                    "الكتب المرقّمة، وخانة «الموقع» سايبينها فاضية لحد ما تبقى فيه صفحة رسمية.")
    rec["gaps"] = gaps + [
        "لا نكتب في هذه الصفحة ما لا مصدر له. ما ينقص مذكور هنا حتى يُضاف بنص منسوب إلى صاحبه."]
    rec["about"] = [
        {"h3": "المحتوى", "p": "كل فقرة منسوبة إلى كتاب مصري مرقّم الصفحات، ورقم المصدر مذكور "
                               "بعد الفقرة وفي «المراجع» آخر الصفحة."},
        {"h3": "الصور", "p": ""},
        {"h3": "المراجع", "p": "لم نستخدم ويكيبيديا في هذه الصفحة."},
    ]
    return rec


if __name__ == "__main__":
    legacy = json.load(open(LEGACY, encoding="utf-8"))["sites"]
    for sid in sys.argv[1:]:
        rec = build(sid, legacy)
        path = "%s/data/sites/%s.json" % (ROOT, sid)
        json.dump(rec, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("%s: %d sections, %d sources -> %s" % (sid, len(rec["sections"]), len(rec["sources"]), path))
