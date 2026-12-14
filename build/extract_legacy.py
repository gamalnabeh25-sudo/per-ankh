"""One-off: pull documented content out of the existing site and tomb pages.

Emits /tmp/legacy.json with:
  sites[site_id] = {sections:[{id,title,badge,paras:[{text,note}],links:[]}], sources:[...]}
  tombs[tomb_id] = {site_id,num,title,sub,badge,lead,facts:[{k,v}],sections:[{id,title,paras:[{text,refs}]}],sources:[{n,cit,meta,url}]}
"""
import json
import re
import glob
import html as H

ROOT = "/tmp/pa"


def strip(t):
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", H.unescape(t)).strip()


def site_sections(path):
    s = open(path, encoding="utf-8").read()
    out = []
    for m in re.finditer(r'<section class="panel" id="([^"]+)"><h2>(.*?)</h2>(.*?)</section>', s, re.S):
        sid, head, body = m.group(1), m.group(2), m.group(3)
        badge = ""
        bm = re.search(r'<span class="bdg (\w)">(.*?)</span>', head)
        if bm:
            badge = strip(bm.group(2))
        title = strip(re.sub(r'<span class="bdg[^"]*">.*?</span>', "", head))
        title = re.sub(r"^\d+", "", title).strip()
        paras, links = [], []
        for pm in re.finditer(r"<p([^>]*)>(.*?)</p>", body, re.S):
            cls = pm.group(1)
            txt = strip(pm.group(2))
            if not txt:
                continue
            paras.append({"text": txt, "note": "note" in cls})
        for lm in re.finditer(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', body, re.S):
            links.append({"href": lm.group(1), "text": strip(lm.group(2))})
        out.append({"id": sid, "title": title, "badge": badge, "paras": paras, "links": links})
    return out


def tomb_record(path):
    s = open(path, encoding="utf-8").read()
    rec = {}
    m = re.search(r'<span class="badge num">(.*?)</span>', s)
    rec["num"] = strip(m.group(1)) if m else ""
    m = re.search(r'<h1>(.*?)</h1>', s)
    rec["title"] = strip(m.group(1)) if m else ""
    m = re.search(r'<p class="sub">(.*?)</p>', s)
    rec["sub"] = strip(m.group(1)) if m else ""
    m = re.search(r'<p class="lead">(.*?)</p>', s, re.S)
    rec["lead"] = strip(m.group(1)) if m else ""
    rec["facts"] = [{"k": strip(a), "v": strip(b)} for a, b in
                    re.findall(r'<span class="k">(.*?)</span><span class="v">(.*?)</span>', s, re.S)]
    secs = []
    for sm in re.finditer(r'<section id="([^"]+)"><h2>(.*?)</h2>(.*?)</section>', s, re.S):
        sid, title, body = sm.group(1), strip(sm.group(2)), sm.group(3)
        paras = []
        for pm in re.finditer(r"<p>(.*?)</p>", body, re.S):
            raw = pm.group(1)
            refs = [int(x) for x in re.findall(r'<a href="#src-(\d+)">', raw)]
            txt = strip(raw)
            if txt:
                paras.append({"text": txt, "refs": refs})
        if paras:
            secs.append({"id": sid, "title": title, "paras": paras})
    rec["sections"] = secs
    srcs = []
    for lm in re.finditer(r'<li id="src-(\d+)">(.*?)</li>', s, re.S):
        n = int(lm.group(1))
        raw = lm.group(2)
        cit = strip(re.search(r'<span class="cit"[^>]*>(.*?)</span>', raw, re.S).group(1)) if 'class="cit"' in raw else ""
        meta = strip(re.search(r'<span class="meta">(.*?)</span>', raw, re.S).group(1)) if 'class="meta"' in raw else ""
        um = re.search(r'<a class="u"[^>]*href="([^"]+)"', raw)
        srcs.append({"n": n, "cit": cit, "meta": meta, "url": um.group(1) if um else ""})
    rec["sources"] = srcs
    return rec


data = {"sites": {}, "tombs": {}}
for p in glob.glob(ROOT + "/sites/*/index.html"):
    sid = p.split("/sites/")[1].split("/")[0]
    if sid == "index.html":
        continue
    data["sites"][sid] = site_sections(p)
for p in glob.glob(ROOT + "/sites/*/tombs/*/index.html"):
    tid = p.split("/tombs/")[1].split("/")[0]
    sid = p.split("/sites/")[1].split("/")[0]
    r = tomb_record(p)
    r["site_id"] = sid
    r["path"] = p
    data["tombs"][sid + "/" + tid] = r

json.dump(data, open("/tmp/legacy.json", "w"), ensure_ascii=False, indent=1)
for k, v in data["sites"].items():
    print("SITE", k, [(s["id"], s["title"][:30], len(s["paras"])) for s in v])
for k, v in data["tombs"].items():
    words = len(re.findall(r"[\u0600-\u06FF]+", " ".join(p["text"] for s in v["sections"] for p in s["paras"]) + " " + v["lead"]))
    print("TOMB", k, v["num"], v["title"], "| secs", len(v["sections"]), "| words", words, "| srcs", len(v["sources"]))
