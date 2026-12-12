#!/usr/bin/env python3
"""Render one tomb section JSON into a standalone Arabic RTL HTML page.

Usage: python3 render_tomb.py bh-02-amenemhat.json out.html
The pattern is deliberately dumb: every tomb section on the site comes from one
record of this shape, so a new tomb is a new JSON file, never new markup.
"""
import json, re, sys, html

SRC_LABEL = {"arabic": "مصادر عربية", "foreign": "مصادر أجنبية"}

PLAN_TMPL = """
<figure class="plan">
<svg viewBox="0 0 620 300" role="img" aria-label="مخطط تخطيطي لصالة الأعمدة">
  <rect x="110" y="50" width="400" height="200" fill="#12161c" stroke="#3a424c" stroke-width="2"/>
  {shrine_box}
  <line x1="110" y1="120" x2="110" y2="180" stroke="#c8a45c" stroke-width="3" stroke-dasharray="7 6"/>
  <text x="310" y="160" text-anchor="middle" fill="#a99f8c" font-size="15" direction="rtl">{hall_label}</text>
  <g font-size="13" fill="#0e1116" text-anchor="middle">
    <circle cx="110" cy="150" r="13" fill="#c8a45c"/><text x="110" y="155">1</text>
    <circle cx="310" cy="50" r="13" fill="#c8a45c"/><text x="310" y="55">2</text>
    <circle cx="480" cy="150" r="13" fill="#c8a45c"/><text x="480" y="155">3</text>
    <circle cx="310" cy="250" r="13" fill="#c8a45c"/><text x="310" y="255">4</text>
  </g>
  <g stroke="#a99f8c" stroke-width="1.5" fill="none" stroke-linecap="round">
    <line x1="592" y1="58" x2="592" y2="26"/>
    <polyline points="586,32 592,26 598,32"/>
  </g>
  <text x="592" y="74" text-anchor="middle" fill="#a99f8c" font-size="12">شمال</text>
  <text x="600" y="290" text-anchor="start" fill="#7d7a70" font-size="12">تخطيطي غير مقياسي</text>
</svg>
<figcaption>مخطط تخطيطي غير مقياسي: يبين ترتيب الجدران الأربعة وموضع المدخل في الجدار الغربي{shrine_note}، ولا يمثل أبعاداً ولا مساحة. الأرقام تشير إلى القائمة تحته، ووصف كل جدار من كتاب نيوبري.</figcaption>
<ol class="legend">
{legend_items}
</ol>
</figure>
"""



def cite(text, valid=None):
    """[1][2] -> superscript reference markers, but only for numbers that are
    real sources in this record. A bracket number that is part of a quotation
    or of another work's reference (Porter and Moss writes "p. 319 [28]") is
    left as plain text, so a page can never print a link that resolves to
    nothing."""
    text = html.escape(text)

    def rep(m):
        n = int(m.group(2))
        if valid is not None and n not in valid:
            return m.group(0)
        return (m.group(1) + "\u2060" + '<sup class="ref"><a href="#src-'
                + str(n) + '">' + str(n) + "</a></sup>")

    return re.sub(r"(\S?)\[(\d+)\]", rep, text)


def render(rec):
    leg = rec.get("plan_legend") or {}
    WALL_NAMES = {"west": "الجدار الغربي", "north": "الجدار الشمالي",
                  "east": "الجدار الشرقي", "south": "الجدار الجنوبي",
                  "floor": "الأرضية"}
    legend_items = "".join(
        f'<li><b>{i} — {name}:</b> {html.escape(str(text))}</li>'
        for i, (key, text) in enumerate(leg.items(), start=1)
        for name in [WALL_NAMES.get(key, key)]
    )
    shrine_box = ('<rect x="500" y="110" width="60" height="80" fill="none" stroke="#c8a45c" stroke-width="1.5" stroke-dasharray="5 4"/>' if rec.get("plan_shrine", True) else "")
    badge_note = ('<p class="badgenote">الشارة تعني أن المعلومات على هذه الصفحة مسندة إلى مصدر منشور، لا أن صاحب المقبرة معروف.</p>'
                  if rec.get("status") != "documented" else "")
    shrine_note = " والمقصورة في الشرقي" if rec.get("plan_shrine", True) else ""
    if rec.get("plan_svg"):
        with open(rec["plan_svg"], encoding="utf-8") as fh:
            svg_src = fh.read().strip()
        cap = (f'<figcaption>{html.escape(rec["plan_caption"])}</figcaption>'
               if rec.get("plan_caption") else "")
        leg = f'<ol class="legend">{legend_items}</ol>' if legend_items else ""
        plan = f'<figure class="plan"><div class="svgwrap">{svg_src}</div>{cap}{leg}</figure>'
    elif rec.get("show_plan", True):
        plan = (PLAN_TMPL.replace("{legend_items}", legend_items).replace("{shrine_box}", shrine_box).replace("{shrine_note}", shrine_note)
                .replace("{hall_label}", rec.get("plan_hall_label", "صالة الأعمدة")))
    else:
        plan = ""
    facts = "".join(
        f'<div class="fact"><span class="k">{html.escape(f["k"])}</span>'
        f'<span class="v">{html.escape(f["v"])}</span></div>'
        for f in rec["facts"]
    )
    valid_nums = {s["n"] for s in rec["sources"]}
    sections = []
    for s in rec["sections"]:
        paras = "".join(f"<p>{cite(p, valid_nums)}</p>" for p in s["paras"])
        sections.append(
            f'<section id="{s["id"]}"><h2>{html.escape(s["title"])}</h2>{paras}</section>'
        )
    silences = "".join(f"<li>{html.escape(x)}</li>" for x in rec.get("silences", []))
    _slots = "".join(
        f'<figure class="slot"><div class="ph">{html.escape(s["shows_ar"])}</div>'
        '<figcaption>صورة مطلوبة</figcaption></figure>'
        for s in rec.get("image_slots", [])
    )
    # No empty slot grids: a page shows a photograph or says nothing. The record keeps
    # every slot for the next agent; the page only draws the grid when a slot has a file.
    slots_block = (f'<div class="note"><h2>الصور</h2><div class="gallery">{_slots}</div></div>'
                   if any(s.get("src") for s in rec.get("image_slots", [])) else "")
    srcs = []
    for lang in ("arabic", "foreign"):
        group = [s for s in rec["sources"] if s.get("lang") == lang]
        if not group:
            continue
        rows = []
        for s in group:
            where = f'، {html.escape(s["where"])}' if s.get("where") else ""
            year = f'، {s["year"]}' if s.get("year") else ""
            direction = 'rtl' if lang == 'arabic' else 'ltr'
            direction = 'rtl' if lang == 'arabic' else 'ltr'
            rows.append(
                f'<li id="src-{s["n"]}"><span class="num">{s["n"]}</span>'
                f'<span class="cit" dir="{direction}">{html.escape(s["author"])}، <i>{html.escape(s["title"])}</i>'
                f'{year}.</span>'
                f'<span class="meta">{where.lstrip("، ")}</span>'
                + (f'<a class="u" dir="ltr" href="{s["url"]}">{s["url"]}</a>' if s.get("url") else "")
                + '</li>'
            )
        srcs.append(f'<h3>{SRC_LABEL[lang]}</h3><ol class="srcs">{"".join(rows)}</ol>')

    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(rec["title_ar"])} — بر عنخ</title>
<style>
:root{{--ink:#e9e2d3;--muted:#a99f8c;--gold:#c8a45c;--bg:#0e1116;--panel:#151a21;--line:#2a3038}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);
 font-family:"Noto Naskh Arabic","Amiri","Segoe UI",serif;line-height:1.95;font-size:17px}}
.wrap{{max-width:820px;margin:0 auto;padding:28px 20px 64px}}
header{{border-bottom:1px solid var(--line);padding-bottom:18px;margin-bottom:26px;text-align:right}}
.badge{{display:inline-block;border:1px solid var(--gold);color:var(--gold);
 border-radius:999px;padding:2px 12px;font-size:13px;margin:0 0 12px 6px}}
.badge.num{{border-color:var(--line);color:var(--muted)}}
h1{{font-size:30px;margin:0 0 6px;line-height:1.4}}
.sub{{color:var(--muted);font-size:16px;margin:0}}
.badgenote{{color:#8d8577;font-size:13px;margin:10px 0 0}}
.lead{{font-size:18px;color:#d8d0bf;border-right:3px solid var(--gold);
 padding-right:14px;margin:22px 0 28px}}
.facts{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 30px}}
.fact:last-child:nth-child(odd){{grid-column:1/-1}}
.fact{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 12px}}
.fact .k{{display:block;color:var(--muted);font-size:13px}}
.fact .v{{display:block;font-size:15px}}
h2{{font-size:22px;margin:34px 0 10px;color:#f1e9d8;border-bottom:1px solid var(--line);padding-bottom:6px}}
p{{margin:0 0 14px}}
sup.ref a{{color:var(--gold);text-decoration:none;font-size:12px;padding:0 1px}}
.plan{{margin:6px 0 26px;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}}
.plan svg{{width:100%;max-width:680px;height:auto;display:block;margin:0 auto}}
.plan figcaption{{color:#b3a992;font-size:15px;margin-top:8px;text-align:center}}
.legend{{list-style:none;padding:0;margin:12px 0 0;display:grid;grid-template-columns:1fr;gap:6px;font-size:14px}}
.legend b{{color:var(--gold);font-weight:600}}
@media(max-width:640px){{.legend{{grid-template-columns:1fr}}}}
.note{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:30px 0}}
.note h2{{margin-top:0;border:0;font-size:19px}}
.gallery{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}}
.slot{{margin:0}}
.slot .ph{{aspect-ratio:4/3;border:1px dashed var(--line);border-radius:10px;
 display:flex;align-items:center;justify-content:center;text-align:center;
 color:var(--muted);font-size:13px;padding:8px;background:#12161c}}
.slot figcaption{{color:var(--muted);font-size:12px;margin-top:4px;text-align:center}}
ol.srcs{{list-style:none;padding:0;margin:0}}
ol.srcs li{{display:block;padding:10px 0;border-bottom:1px dashed var(--line);font-size:14px}}
ol.srcs .cit{{display:block;padding-right:26px}}
ol.srcs .meta{{display:block;color:var(--muted);font-size:13px;padding-right:26px}}
ol.srcs .num{{float:right;color:var(--gold);width:22px}}
ol.srcs a.u{{display:block;color:#9fb4c9;word-break:break-all;font-size:12px;text-align:left}}
@media(max-width:640px){{.facts{{grid-template-columns:1fr}}.gallery{{grid-template-columns:1fr 1fr}}h1{{font-size:25px}}}}
</style></head><body><div class="wrap">
<header>
 <span class="badge num">{html.escape(rec.get("site_label_ar", rec["site_id"]))} {html.escape(rec["tomb_number"])}</span>
 <span class="badge">{html.escape(rec["badge"])}</span>
 <h1>{html.escape(rec["title_ar"])}</h1>
 <p class="sub">{html.escape(rec["subtitle_ar"])}</p>
 {badge_note}
</header>
<p class="lead">{html.escape(rec["lead_ar"])}</p>
<div class="facts">{facts}</div>
{plan}
{''.join(sections)}
<div class="note"><h2>ما لا تقوله المصادر</h2><ul>{silences}</ul></div>
{slots_block}
<div class="note"><h2>المصادر</h2>{''.join(srcs)}</div>
</div></body></html>"""


if __name__ == "__main__":
    rec = json.load(open(sys.argv[1], encoding="utf-8"))
    open(sys.argv[2], "w", encoding="utf-8").write(render(rec))
    print("wrote", sys.argv[2])
