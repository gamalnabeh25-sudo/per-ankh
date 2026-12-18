"""Render a site page from data/sites/<id>.json using the architecture page as the shell.

The look is not re-invented: the shell (head, nav, crumb, CSS, footer, community,
language switch, open/close-all, reference card) is read from architecture/index.html,
and only the <article> is generated from the record.
"""
import json
import os
import re
import sys
import html as H
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = ROOT + "/architecture/index.html"
SITE_URL = "https://per-ankh-egypt.vercel.app"

BADGE_CLASS = {"موثّق": "v", "محل خلاف": "d", "لم يُتحقق منه": "u"}

# --- مشغّل الاستماع (نارمر، بالحرف) -------------------------------------------
# الماركب والـJS منقولين من kings/001-narmr. الستايل مش هنا: مكانه pa-standard.css
# (build/pa-audio-player.css هو الباتش الجاهز للنقل عند وكيل النظام).

ICON_PLAY = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
             '<path d="M7 4.5v15a1 1 0 001.5.86l12-7.5a1 1 0 000-1.72l-12-7.5A1 1 0 007 4.5z"/></svg>')


def audio_map(site_id, rec, audio_dir=None):
    """S بيتحسب من الملفات اللي على القرص وقت البناء، مش من قائمة مكتوبة بإيد.
    مفيش ملفات => {} => مفيش زرار ومفيش مشغّل في الصفحة."""
    d = audio_dir or os.path.join(ROOT, "sites", site_id, "audio")
    if not os.path.isdir(d):
        return {}
    parts = {}
    for f in sorted(os.listdir(d)):
        m = re.match(r"^(.+)-(\d+)\.mp3$", f)
        if not m:
            continue
        sid_, n = m.group(1), int(m.group(2))
        parts[sid_] = max(parts.get(sid_, 0), n)
    titles = {sec["id"]: sec["title"] for sec in rec["sections"]}
    return {k: [titles[k], v] for k, v in parts.items() if k in titles}


def lbtn(sid, title, icon=False):
    if icon:
        return ('<button class="lbtn" type="button" data-s="%s" aria-label="استمع إلى قسم %s">%s'
                '<span>استمع لهذا القسم</span><small>صوت اصطناعي</small></button>'
                % (esc(sid), esc(title), ICON_PLAY))
    return ('<button class="lbtn" type="button" data-s="%s" data-title="%s"><span>استمع لهذا القسم</span>'
            '<small>صوت اصطناعي</small></button>' % (esc(sid), esc(title)))


BAD_SEL = (".acc:before", ".acc:after", ".ch:before", ".ch::before")

def _split_rules(css):
    """Yield (selector, body, raw) for top-level rules only; nested at-rules kept whole."""
    i, n = 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            yield None, None, css[i:]
            return
        sel = css[i:j]
        depth, k = 0, j
        while k < n:
            if css[k] == "{":
                depth += 1
            elif css[k] == "}":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        body = css[j + 1:k]
        yield sel.strip(), body, css[i:k + 1]
        i = k + 1

def strip_rules(page):
    out, i = [], 0
    while True:
        a = page.find("<style", i)
        if a < 0:
            out.append(page[i:]); break
        b = page.find(">", a) + 1
        c = page.find("</style>", b)
        if c < 0:
            out.append(page[i:]); break
        out.append(page[i:b])
        css = page[b:c]
        kept = []
        for sel, body, raw in _split_rules(css):
            if sel is None:
                kept.append(raw); continue
            if sel.startswith("@") or "{" in body:
                kept.append(raw); continue          # nested at-rule: keep whole
            if any(bad in sel for bad in BAD_SEL):
                continue
            if "var(--ac)" in body and (".acc" in sel or "summary" in sel):
                continue
            if sel.startswith(".k") and "--ac:" in body:
                continue
            kept.append(raw)
        out.append("".join(kept))
        i = c
    return "".join(out)

EXTRA_CSS = """
/* card fixes: no accent stripe, chevron clipped inside, title centred */
.acc:after{display:none!important}
.acc>summary{overflow:hidden!important}
.acc>summary::after{content:"";position:absolute;inset:auto 0 0 0;height:70%;background:linear-gradient(180deg,rgba(4,10,20,0),rgba(4,10,20,.62) 38%,rgba(4,10,20,.90) 62%,rgba(4,10,20,.96));pointer-events:none;z-index:1}
.acc>summary .t{top:auto!important;bottom:6%!important;transform:none!important;left:8%!important;right:8%!important;background:none!important;border-radius:0!important;box-shadow:none!important;text-shadow:0 2px 10px #000,0 0 4px #000;z-index:2;max-height:70%;overflow:hidden}
.acc>summary .n{z-index:2}
/* chevron: same slot and size as Narmer .pa-sec-ch (44x44, inline-start/top) */
.acc>summary .ch{top:10px!important;bottom:auto!important;inset-inline-start:10px!important;inset-inline-end:auto!important;width:44px!important;height:44px!important;margin:0!important;border:0!important;background:none!important;border-radius:0!important;z-index:3}
@media(max-width:420px){.acc>summary .t{left:8%!important;right:8%!important;font-size:15px!important;padding:6px 8px!important}}

/* --- site page hero (own classes, no fight with the shell) --- */
.sp-hero{position:relative;margin:0 -16px;min-height:clamp(360px,46vw,560px);display:flex;align-items:flex-end;
  justify-content:center;overflow:hidden;isolation:isolate}
.sp-hero-img{position:absolute;inset:0;z-index:-1}
.sp-hero-img img{width:100%;height:100%;object-fit:cover;object-position:center 42%;display:block}
.sp-hero-img:after{content:"";position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(7,10,18,.18) 0%,rgba(7,10,18,.45) 46%,rgba(7,10,18,.94) 100%)}
.sp-hero-txt{position:relative;padding:0 18px 30px;text-align:center;width:100%;max-width:760px}
.sp-hero .en{display:block;color:#e8c47a;font-size:12.5px;letter-spacing:.24em;margin-bottom:6px;text-shadow:0 2px 8px #000}
.sp-hero h1{margin:0;font-size:clamp(38px,8.4vw,82px);line-height:1.15;font-weight:800;
  background:linear-gradient(180deg,#fff6d2,#e8c47a 55%,#b98a2c);-webkit-background-clip:text;background-clip:text;
  color:transparent;-webkit-text-fill-color:transparent;filter:drop-shadow(0 4px 16px rgba(0,0,0,.95))}
.sp-hero .sub{margin:10px auto 0;max-width:640px;color:#f7ead0;font-size:16px;line-height:1.8;
  text-shadow:0 2px 10px rgba(0,0,0,.95)}
/* the banner image carries the section title: keep the shell's text nodes for screen readers only */
.acc>summary .t{color:#fff6da!important;font-weight:800!important;font-size:clamp(19px,2.4vw,34px)!important;
  text-shadow:0 2px 10px #000,0 0 3px #000!important}
.acc>summary .n{position:absolute!important;width:1px!important;height:1px!important;overflow:hidden!important;
  clip:rect(0 0 0 0)!important;padding:0!important;border:0!important;background:none!important}
.acc>summary .bnr{border-radius:13px}
/* --- facts chips, link cards, misc --- */
.facts{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:16px 4px 2px}
.facts .fact{display:flex;gap:8px;align-items:baseline;padding:6px 12px;border:1px solid rgba(226,180,87,.35);
  border-radius:999px;background:rgba(20,16,10,.72);font-size:13.5px}
.facts .fact b{color:#f0d28a;font-weight:700}
.facts .fact span{color:#eadfc8}
.kcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:12px 0 4px;padding:0;list-style:none}
.kcards a{display:block;padding:11px 12px;border-radius:12px;border:1px solid rgba(138,90,0,.35);background:#fffaf0;text-decoration:none;color:#2a2013}
.kcards a b{display:block;color:#8a5a00;font-size:16px}
.kcards a span{display:block;font-size:13px;color:#5b4a2c;margin-top:2px}
.kcards a:hover{border-color:#c8552d;background:#fff6e2}
.sec-audio{display:inline-flex;align-items:center;gap:7px;margin:0 0 10px;padding:5px 12px;border-radius:999px;
  border:1px solid rgba(138,90,0,.4);background:#fff6e2;color:#8a5a00;font:inherit;font-size:13px;cursor:default;opacity:.85}
.sec-audio svg{width:13px;height:13px}
.acc>.body .note{font-size:14px;color:#6a5a3c;border-inline-start:3px solid rgba(138,90,0,.35);
  padding-inline-start:10px;margin:8px 0}
.tlink{display:inline-flex;align-items:center;gap:6px;margin-top:10px;padding:7px 14px;border-radius:999px;
  background:#8a5a00;color:#fff6e2!important;text-decoration:none;font-size:14px}
.tlink:hover{background:#c8552d}
.facts-in{display:grid;gap:0;margin:10px 0 14px;border:1px solid rgba(138,90,0,.3);border-radius:10px;background:#fffaf0}
.facts-in .row{display:flex;gap:12px;padding:8px 12px;border-top:1px dashed rgba(138,90,0,.25);font-size:15px}
.facts-in .row:first-child{border-top:0}
.facts-in .row b{flex:0 0 130px;color:#8a5a00}
@media(max-width:520px){.facts-in .row{display:block}.facts-in .row b{display:block;flex:none;margin-bottom:2px}}
/* the source sheet is a fixed element: in print it would repeat on every page as a cream bar */
@media print{#csheet{display:none!important}}
"""


# How a source is shown. The owner has not decided between a source line beside the
# paragraph and a bibliography at the foot of the page, so both live behind one switch
# instead of two builds of the site:
#
#   refs   the [n] superscripts and the المراجع panel - what the pages carry today
#   both   the same, plus a «المصدر: …» line under every paragraph that has a reference
#
#   python3 build/render_site.py 06-abydws            (SITE_SOURCES=both for the other)
#   SITE_SOURCES=both python3 build/render_site.py 06-abydws
SOURCES = os.environ.get("SITE_SOURCES", "refs")


def src_line(refs, sources):
    """The source line that sits under a paragraph, when the switch asks for it."""
    if SOURCES != "both" or not refs:
        return ""
    parts = []
    for n in refs:
        src = sources[n - 1]
        cit = esc(src["cit"] + ("، " + src["meta"] if src.get("meta") else ""))
        parts.append('<a href="#r%d">%s</a>' % (n, cit))
    return '<p class="src-line">المصدر: %s</p>' % " · ".join(parts)


def esc(t):
    return H.escape(t, quote=False)


def sup(refs, sources):
    out = []
    for n in refs:
        src = sources[n - 1]
        title = esc(src["cit"] + ("، " + src["meta"] if src["meta"] else ""))
        out.append('<sup title="%s"><a href="#r%d">[%d]</a></sup>' % (title, n, n))
    return "".join(out)


BADGE_TITLE = {
    "موثّق": "من مصدر مصري رسمي أو كتاب متخصص، ومذكور في مصدر مرقّم يمكن فتحه.",
    "محل خلاف": "الرأي منسوب لصاحبه، والصفحة تذكر أن الباحثين أو المصادر مختلفون فيه.",
    "لم يُتحقق منه": "من مصدر واحد ولم يُتحقق منه في مصدر ثانٍ.",
}


def island(t):
    """نص مختلط: الجزء كله في bdi باتجاه الأغلبية، وكل مقطع بالاتجاه التاني
    بيتعزل جوّاه في bdi خاصة. كده الترتيب المنطقي بيتحفظ ومفيش قفز بين السطور."""
    ar = len(re.findall(r"[\u0600-\u06FF]", t))
    lat = len(re.findall(r"[A-Za-z]", t))
    d = "rtl" if ar >= lat else "ltr"
    other = "ltr" if d == "rtl" else "rtl"
    # مقاطع العربية = حروف عربية + مسافات وترقيم عربي بينها
    runs = re.split(r"([\u0600-\u06FF][\u0600-\u06FF\s\u060C\u061B\u061F«»\u0600-\u06FF]*[\u0600-\u06FF]|[\u0600-\u06FF])", t)
    out = []
    for r in runs:
        if not r:
            continue
        has_ar = bool(re.search(r"[\u0600-\u06FF]", r))
        if (d == "ltr" and has_ar) or (d == "rtl" and not has_ar and re.search(r"[A-Za-z]", r)):
            out.append('<bdi dir="%s">%s</bdi>' % (other, esc(r)))
        else:
            out.append(esc(r))
    return '<bdi dir="%s">%s</bdi>' % (d, "".join(out))


def emph(t):
    """**نص** في الداتا يبقى <b>نص</b>. التشديد بعلامة في النص، والتهريب قبله عشان
    أي وسم في المحتوى يتعامل كنص مش كماركب."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(t))


def badge(b):
    if not b:
        return ""
    return ('<span class="bdg %s" title="%s">%s</span>'
            % (BADGE_CLASS.get(b, "v"), esc(BADGE_TITLE.get(b, "")), esc(b)))


def banner(site, sec):
    base = "/sites/%s/banners/%s" % (site, sec["id"])
    # a record whose file did not land must not print a broken <img>: the section head
    # then renders without a picture instead of pointing at a 404. The gate still fails
    # (check_site_banners.py), so this only decides what a premature deploy would show.
    if not os.path.exists("%s/sites/%s/banners/%s.webp" % (ROOT, site, sec["id"])):
        return ""
    return ('<picture><source type="image/webp" srcset="%s.720.webp 720w, %s.1000.webp 1000w" '
            'sizes="(max-width:760px) 92vw, 65vw"><img class="bnr" src="%s.webp" alt="%s" loading="lazy" '
            'width="1000" height="667" decoding="async"></picture>') % (base, base, base, esc(sec["title"]))


AUDIO_SVG = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
             '<path d="M7 4.5v15a1 1 0 001.5.86l12-7.5a1 1 0 000-1.72l-12-7.5A1 1 0 007 4.5z"/></svg>')


def render_section(site, sec, i, sources, kind_class="", audio=None):
    kind_class = (" " + kind_class) if kind_class else ""
    has_au = bool(audio and sec["id"] in audio)
    b1 = lbtn(sec["id"], sec["title"]) if has_au else ""
    b2 = lbtn(sec["id"], sec["title"], icon=True) if has_au else ""
    if sec.get("kind") == "links":
        body = []
        body.append('<div class="pa-sec-body">' + b1 + '<div class="body">' + b2)
        for b in sec.get("blocks", []):
            if b.get("h3"):
                body.append("<h3>%s</h3>" % esc(b["h3"]))
            for p in b["paras"]:
                body.append('<p class="pt">%s%s%s</p>%s' % (badge(p.get("badge")), esc(p["t"]),
                                                           sup(p.get("refs", []), sources),
                                                           src_line(p.get("refs", []), sources)))
        if sec.get("items"):
            body.append('<ul>')
            for it in sec["items"]:
                txt = it["text"]
                m = re.match(r"^(.*?)(?=الأسرة|جبانة|الدولة|$)", txt)
                name = (m.group(1) if m else txt).strip()
                meta = txt[len(name):].strip()
                body.append('<li><a href="%s"><b>%s</b><span>%s</span></a></li>' % (esc(it["href"]), esc(name), esc(meta)))
            body.append("</ul>")
        body.append("</div></div>")
        return ('<details class="acc pa-sec%s" id="%s"><summary class="pa-sec-head nob">'
                '<span class="pa-sec-n">%d</span><span class="pa-sec-t">%s</span></summary>%s</details>'
                % (kind_class, sec["id"], i, esc(sec["title"]), "".join(body)))

    body = ['<div class="pa-sec-body">' + b1 + '<div class="body">' + b2]
    if sec.get("facts"):
        body.append('<div class="stats">')
        for f in sec["facts"]:
            body.append('<div class="stat"><b>%s</b><span>%s</span></div>' % (esc(f["k"]), esc(f["v"])))
        body.append("</div>")
    for b in sec.get("blocks", []):
        if b.get("h3"):
            body.append("<h3>%s</h3>" % esc(b["h3"]))
        for p in b["paras"]:
            body.append('<p class="pt">%s%s%s</p>%s' % (badge(p.get("badge") or sec.get("badge")), emph(p["t"]),
                                                        sup(p.get("refs", []), sources),
                                                        src_line(p.get("refs", []), sources)))
        for n in b.get("notes", []):
            body.append('<p class="note">%s</p>' % esc(n))
    if sec.get("items"):
        body.append("<ul>")
        for it in sec["items"]:
            body.append('<li><b>%s</b> <span>%s</span>%s</li>'
                        % (esc(it["name"]), emph(it["line"]), sup(it.get("refs", []), sources)))
        body.append("</ul>")
    if sec.get("link"):
        body.append('<p><a href="%s">%s ←</a></p>' % (esc(sec["link"]["href"]), esc(sec["link"]["text"])))
    body.append("</div></div>")
    return ('<details class="acc pa-sec%s" id="%s"><summary class="pa-sec-head">%s'
            '<span class="pa-sec-n">%d</span><span class="pa-sec-t">%s</span><span class="pa-sec-ch"></span>'
            '</summary>%s</details>'
            % (kind_class, sec["id"], banner(site, sec), i, esc(sec["title"]), "".join(body)))


def plain_panel(pid, title, num, inner):
    """بانر-ليس قسم، على هيكل النظام: pa-sec + pa-sec-head plain + pa-sec-n/t."""
    return ('<details class="acc pa-sec" id="%s"><summary class="pa-sec-head plain">'
            '<span class="pa-sec-n">%s</span><span class="pa-sec-t">%s</span></summary>'
            '<div class="pa-sec-body">%s</div></details>'
            % (pid, ar_num(num), esc(title), inner))

def photo_credits(site):
    """Photo attribution, last thing on the page (licence condition for CC BY / CC BY-SA).
    Two lines per source at every width: section name, then "photographer · licence"
    as one LTR island so it never splits. The share-alike condition is stated once."""
    path = "%s/data/sites/photos-%s.json" % (ROOT, site)
    if not os.path.exists(path):
        return ""
    d = json.load(open(path, encoding="utf-8"))
    if not d.get("photos"):
        return ""
    secs = json.load(open("%s/data/sites/%s.json" % (ROOT, site), encoding="utf-8"))["sections"]
    n_sec = len(secs)
    titles = {x["id"]: x["title"] for x in secs}
    rows = []
    for p in d["photos"]:
        rows.append('<div class="cred"><span class="dot" aria-hidden="true">·</span><span class="txt">'
                    '<b>%s</b><span class="meta" dir="ltr"><a href="%s" rel="noopener" target="_blank">%s</a><span class="lic">%s</span></span>'
                    '</span></div>'
                    % (esc(titles.get(p["section"], p["section"])), esc(p["page"]),
                       esc(p["author"]), esc(p["license"])))
    style = ('<style>'
             '#photo-credits .cred{display:flex;gap:.55em;align-items:baseline;margin:0;padding:11px 0;'
             'border-bottom:1px solid var(--line-gold)}'
             '#photo-credits .cred:last-child{border-bottom:0}'
             '#photo-credits .cred .dot{flex:none;color:var(--gold-500)}'
             '#photo-credits .cred .txt{flex:1;min-width:0;display:block;text-align:start}'
             '#photo-credits .cred .txt b{display:block;color:var(--gold-100);font-weight:700;line-height:1.6}'
             '#photo-credits .cred .meta{display:block;font-size:.92em;color:#9FB0C4;line-height:1.7;'
             'text-align:right;unicode-bidi:isolate}'
             '#photo-credits .cred .meta a{color:inherit}'
             '#photo-credits .cred .meta .lic{margin-inline-start:.6em;white-space:nowrap;opacity:.85}'
             '</style>')
    inner = (style +
             '<p class="note">كل الصور برخص حرّة تسمح بالاستخدام مع نسبة المصوّر، وCC BY-SA بتفرض المشاركة بالمثل على الصورة. اسم المصوّر لينك لصفحة الملف على كومنز.</p>'
             + "".join(rows))
    return plain_panel("photo-credits", "مصادر الصور", n_sec + 3, inner)


def article(rec, audio=None):
    site = rec["site_id"]
    sources = rec["sources"]
    out = ['<article>']
    hero = rec["hero"]
    # a section with no picture must not print an <img> at all: an empty src resolves to
    # the document, so the element points at nothing and every page-measuring tool reads
    # it as an undecoded image
    _himg = (hero.get("img") or "").strip()
    _art = ('<div class="pa-hero-art"><img src="%s" alt="%s" width="1600" height="900" fetchpriority="high" decoding="async"></div>'
            % (esc(_himg), esc(hero["alt"]))) if _himg else ""
    out.append('<header class="pa-hero"><div class="pa-hero-txt">'
               '<p class="pa-eyebrow">%s</p><h1>%s</h1><p class="pa-lede">%s</p></div>%s</header>'
               % (esc(rec["title_en"]), esc(rec["title_ar"]), esc(rec["sub"]), _art))
    out.append('<ul class="pa-stats">')
    for f in rec["facts"]:
        out.append('<li><b>%s</b><span>%s</span></li>' % (esc(f["k"]), esc(f["v"])))
    out.append("</ul>")
    out.append('<div class="pa-tools"><button type="button" data-pa="all"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6l6 6 6-6M6 13l6 6 6-6"/></svg><span>فتح الكل</span></button><button type="button" data-pa="none"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="9.5" r="1.6" fill="currentColor"/><path d="M3.5 18l5.5-5.5 4 4 3-3 4.5 4.5"/></svg><span>إغلاق الكل</span></button></div>')
    for i, sec in enumerate(rec["sections"], 1):
        out.append(render_section(site, sec, i, sources, audio=audio))
    gaps = "".join("<p>%s</p>" % esc(g) for g in rec["gaps"])
    out.append(plain_panel("gaps", "ما ينقص هذه الصفحة", len(rec["sections"]) + 1, gaps))
    refs = ['<p class="note">هذه هي المصادر التي رجعنا إليها. لا نذكر مصدرًا لم نفتحه.</p><ol class="refs" style="list-style:none;padding:0">']
    for s in sources:
        d0 = "rtl" if re.search(r"[\u0600-\u06FF]", s["cit"]) else "ltr"
        line = '<span dir="%s">%s</span>' % (d0, esc(s["cit"]))
        if s["meta"]:
            line += '<p dir="rtl">%s</p>' % esc(s["meta"])
        if s["url"]:
            host = urlsplit(s["url"]).netloc.replace("www.", "")
            line += ('<p><a href="%s" rel="noopener" target="_blank" dir="ltr" title="%s">%s →</a></p>'
                     % (esc(s["url"]), esc(s["url"]), esc(host)))
        refs.append('<li id="r%d">[%d] %s</li>' % (s["n"], s["n"], line))
    refs.append("</ol>")
    out.append(plain_panel("refs", "المراجع", len(rec["sections"]) + 2, "".join(refs)))

def article(rec, audio=None):
    site = rec["site_id"]
    sources = rec["sources"]
    out = ['<article>']
    hero = rec["hero"]
    # a section with no picture must not print an <img> at all: an empty src resolves to
    # the document, so the element points at nothing and every page-measuring tool reads
    # it as an undecoded image
    _himg = (hero.get("img") or "").strip()
    _art = ('<div class="pa-hero-art"><img src="%s" alt="%s" width="1600" height="900" fetchpriority="high" decoding="async"></div>'
            % (esc(_himg), esc(hero["alt"]))) if _himg else ""
    out.append('<header class="pa-hero"><div class="pa-hero-txt">'
               '<p class="pa-eyebrow">%s</p><h1>%s</h1><p class="pa-lede">%s</p></div>%s</header>'
               % (esc(rec["title_en"]), esc(rec["title_ar"]), esc(rec["sub"]), _art))
    out.append('<ul class="pa-stats">')
    for f in rec["facts"]:
        out.append('<li><b>%s</b><span>%s</span></li>' % (esc(f["k"]), esc(f["v"])))
    out.append("</ul>")
    out.append('<div class="pa-tools"><button type="button" data-pa="all"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6l6 6 6-6M6 13l6 6 6-6"/></svg><span>فتح الكل</span></button><button type="button" data-pa="none"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="9.5" r="1.6" fill="currentColor"/><path d="M3.5 18l5.5-5.5 4 4 3-3 4.5 4.5"/></svg><span>إغلاق الكل</span></button></div>')
    for i, sec in enumerate(rec["sections"], 1):
        out.append(render_section(site, sec, i, sources, audio=audio))
    gaps = "".join("<p>%s</p>" % esc(g) for g in rec["gaps"])
    out.append(plain_panel("gaps", "ما ينقص هذه الصفحة", len(rec["sections"]) + 1, gaps))
    refs = ['<p class="note">هذه هي المصادر التي رجعنا إليها. لا نذكر مصدرًا لم نفتحه.</p><ol class="refs" style="list-style:none;padding:0">']
    for s in sources:
        d0 = "rtl" if re.search(r"[\u0600-\u06FF]", s["cit"]) else "ltr"
        line = '<span dir="%s">%s</span>' % (d0, esc(s["cit"]))
        if s["meta"]:
            line += '<p dir="rtl">%s</p>' % esc(s["meta"])
        if s["url"]:
            host = urlsplit(s["url"]).netloc.replace("www.", "")
            line += ('<p><a href="%s" rel="noopener" target="_blank" dir="ltr" title="%s">%s →</a></p>'
                     % (esc(s["url"]), esc(s["url"]), esc(host)))
        refs.append('<li id="r%d">[%d] %s</li>' % (s["n"], s["n"], line))
    refs.append("</ol>")
    out.append(plain_panel("refs", "المراجع", len(rec["sections"]) + 2, "".join(refs)))

    out.append(photo_credits(site))
    out.append("</article>")
    return "\n".join(out)


def ar_num(n):
    return str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


def images_line(site):
    """The «الصور» line in the page's about box must describe THIS page."""
    path = "%s/data/sites/photos-%s.json" % (ROOT, site)
    d = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    n = len(d.get("photos") or [])
    t = len(d.get("temporary") or [])
    parts = []
    if n:
        parts.append("%s صور فوتوغرافية حقيقية لبانرات الأقسام من ويكيميديا كومنز برخص حرّة "
                     "(<bdi dir=\"ltr\">CC BY</bdi> و<bdi dir=\"ltr\">CC BY-SA</bdi>)، "
                     "منسوبة لمصوّريها في «مصادر الصور» آخر الصفحة" % ar_num(n))
    if t:
        parts.append("%s قسمًا بلا صورة حرّة موثّقة، وبانرها بطاقة من عيلة الموقع نفسها "
                     "(كحلي وإطار ذهبي ورقم القسم)" % ar_num(t))
    if not parts:
        parts.append("بانرات الأقسام بطاقات من عيلة الموقع نفسها: رقم القسم وعنوانه")
    parts.append("والفن المولّد على الصفحة صورة واحدة: صورة الغلاف")
    return "؛ ".join(parts) + "."


def build(rec, audio_dir=None):
    shell = open(SHELL, encoding="utf-8").read()
    audio = audio_map(rec["site_id"], rec, audio_dir)
    art = article(rec, audio)
    # replace the article
    a0 = shell.find("<article>")
    a1 = shell.find("</article>") + len("</article>")
    page = shell[:a0] + art + shell[a1:]
    # the shell's narration script (index 0) carries the page's own S; keep its body so it can
    # be re-emitted with THIS page's S when there are audio files, and drop it otherwise.
    scripts = list(re.finditer(r"<script[^>]*>(.*?)</script>", page, re.S))
    narr = scripts[0].group(1)
    page = page[:scripts[0].start()] + page[scripts[0].end():]
    title = "%s | المواقع الأثرية — بر عنخ" % rec["title_ar"]
    desc = rec["sub"][:180]
    url = "%s/sites/%s/" % (SITE_URL, rec["site_id"])
    page = re.sub(r"<title>.*?</title>", "<title>%s</title>" % H.escape(title), page, count=1, flags=re.S)
    page = re.sub(r'<meta name="description" content="[^"]*"', '<meta name="description" content="%s"' % H.escape(desc, quote=True), page, count=1)
    page = re.sub(r'<link rel="canonical" href="[^"]*"', '<link rel="canonical" href="%s"' % url, page, count=1)
    page = re.sub(r'<meta property="og:title" content="[^"]*"', '<meta property="og:title" content="%s"' % H.escape(rec["title_ar"], quote=True), page, count=1)
    page = re.sub(r'<meta property="og:description" content="[^"]*"', '<meta property="og:description" content="%s"' % H.escape(desc, quote=True), page, count=1)
    page = re.sub(r'<meta property="og:url" content="[^"]*"', '<meta property="og:url" content="%s"' % url, page, count=1)
    page = page.replace('<span>زخارف الأقسام مولّدة بالذكاء الاصطناعي، وهي تفسير فني وليست نسخًا من أثر بعينه.</span>', '<span>%s</span>' % images_line(rec["site_id"]), 1)
    refs_line = next((a["p"] for a in rec.get("about", []) if a.get("h3") == "المراجع"), "")
    if refs_line:
        page = page.replace('</ul></aside>', '<li><b>المراجع</b><span>%s</span></li></ul></aside>' % esc(refs_line), 1)
    # crumb: replace the last crumb span with sites + page
    page = re.sub(r'<span aria-current="page">.*?</span>',
                  '<a href="/#sites-details">المواقع الأثرية</a><i aria-hidden="true">‹</i><span aria-current="page">%s</span>'
                  % H.escape(rec["title_ar"]), page, count=1, flags=re.S)
    # extra css before </head>
    # strip shell rules that leak per-section colour (--ac) and stray pseudo-elements into cards
    page = re.sub(r"\.acc:after\{[^}]*\}", "", page)  # verified safe: single flat rule
    # strip the shell's own .acc:after accent stripe (the coloured edge on cards)
    page = re.sub(r"\.acc:after\{[^}]*\}", "", page)
    # NOTE: pa-shell.css expects the new markup (pa-hero / pa-sec); my pages still use the
    # old shell classes, so linking it blanks the article in print. Link restored only after
    # the markup migration. See report: layout breaks with the link in place.
    # drop the 15 shell style blocks measured at 0 changed pixels (block + pixel diff table)
    for _id in ("pa-menu-bg", "pa-menu-cards", "nav-arrows", "back-ctl", "bel-pg",
                "wrapfix", "herofix", "csheetcss", "maatcover", "urlwrap",
                "pa-cap", "pa-brand360"):
        page = re.sub(r'<style id="%s">.*?</style>' % _id, "", page, flags=re.S)
    page = page.replace("<body", '<body class="pa-page"', 1)
    page = page.replace("</head>", '<link rel="stylesheet" href="/assets/pa-shell.css?v=3"><link rel="stylesheet" href="/assets/pa-standard.css?v=2">'
                         '<style>.src-line{font-size:.86em;color:#9FB0C4;margin:-6px 0 14px;line-height:1.7}'
                         '<style>@media(max-width:600px){aside.abt{margin-bottom:64px}}'
                         '</style></head>', 1)
    page = page.replace("</body>", '<script src="/assets/pa-standard.js?v=2" defer></script><script src="/assets/pa-shell.js?v=3" defer></script></body>', 1)
    if audio:
        # المشغّل موجود أصلًا في الشل (مخفى ومعطّل). بنشغّله بس لما يبقى فيه ملف صوت،
        # وبنسيب الـS تتولد من الملفات اللي على القرص.
        S = json.dumps(audio, ensure_ascii=False, separators=(",", ":"))
        pjs = re.sub(r"var S=\{.*?\},\$=function", lambda m: "var S=" + S + ",$=function", narr, count=1, flags=re.S)
        pjs = pjs.replace('"/architecture/audio/"', '"/sites/%s/audio/"' % rec["site_id"])
        assert "__S__" not in pjs
        page = page.replace('id="pl" hidden style="display:none"', 'id="pl"', 1)
        page = page.replace('id="pp" disabled aria-disabled="true"', 'id="pp"', 1)
        page = page.replace("</body>", "<script>" + pjs + "</script>\n</body>", 1)
    return page


if __name__ == "__main__":
    for sid in sys.argv[1:] or ["01-hdbh-algyzh", "07-bny-hsn"]:
        rec = json.load(open("%s/data/sites/%s.json" % (ROOT, sid), encoding="utf-8"))
        page = build(rec)
        out = "%s/sites/%s/index.html" % (ROOT, sid)
        open(out, "w", encoding="utf-8").write(page)
        txt = re.sub(r"<script.*?</script>", " ", page, flags=re.S)
        txt = re.sub(r"<style.*?</style>", " ", txt, flags=re.S)
        nav = txt[txt.find('<div id="pash"'):txt.find("</nav>")] if '<div id="pash"' in txt else ""
        body_txt = txt[txt.find("<article>"):]
        words_all = len(re.findall(r"[\u0600-\u06FF]+", H.unescape(re.sub(r"<[^>]+>", " ", txt))))
        words_art = len(re.findall(r"[\u0600-\u06FF]+", H.unescape(re.sub(r"<[^>]+>", " ", body_txt))))
        print("%s: %d bytes | %d sections | arabic words page=%d article=%d (nav+footer=%d)"
              % (sid, len(page), len(rec["sections"]), words_all, words_art, words_all - words_art))
