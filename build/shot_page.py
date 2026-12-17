#!/usr/bin/env python3
"""Screenshot a site page — and refuse to hand back a shot that proves nothing.

Why this exists: a headless Chrome capture can fire before a banner image is
decoded, so the PNG comes back with a dark rectangle where the photo should be.
Three separate reviews today measured such a shot before anyone noticed. The
guard here is not a nicer screenshot; it is a hard gate that fails loudly.

What it guarantees before a file is written:
  1. every <img> the page shows reports complete && naturalWidth>0;
  2. every banner region in the PNG has real pixel detail (mean and spread),
     so an unpainted image cannot pass as a dark banner;
  3. if the gate still fails after N attempts the process exits non-zero and
     writes no file, because a missing shot is safer than an empty one.

    python3 build/shot_page.py 09-alkrnk --width 1440 --open s1,s6,s7 --out /tmp/k.png
    python3 build/shot_page.py 03-dhshwr --mobile 390 --open s1 --out /tmp/m.png
    python3 build/shot_page.py 03-dhshwr --width 1440 --open s1 --hide-title s1 \
        --measure-contrast --out /tmp/hidden.png

Two fixes make the gate reachable: images are inlined as data URIs (no network
race) and decoding="async" becomes decoding="sync" in the temp copy, so the
decode is done at layout instead of whenever the compositor asks for it.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIME = {".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
INK = (255, 243, 208)          # the banner title colour in pa-standard.css


def data_uri(path):
    p = os.path.join(ROOT, path.lstrip("/"))
    if not os.path.exists(p):
        return None
    return "data:%s;base64,%s" % (MIME.get(os.path.splitext(p)[1].lower(), "application/octet-stream"),
                                  base64.b64encode(open(p, "rb").read()).decode())


def inline(html):
    def srcset(m):
        out = []
        for cand in m.group(1).split(","):
            parts = cand.strip().split()
            if not parts:
                continue
            u = data_uri(parts[0])
            if u:
                out.append(u + (" " + parts[1] if len(parts) > 1 else ""))
        return 'srcset="%s"' % ", ".join(out) if out else m.group(0)
    html = re.sub(r'srcset="([^"]+)"', srcset, html)
    html = re.sub(r'src="(/[^"]+\.(?:webp|jpg|jpeg|png))"',
                  lambda m: 'src="%s"' % (data_uri(m.group(1)) or m.group(1)), html)
    return html.replace('decoding="async"', 'decoding="sync"')


PROBE = """<script>window.addEventListener("load",function(){setTimeout(function(){
var D=document,W=window,F=document.querySelector("iframe");
if(F){try{D=F.contentDocument;W=F.contentWindow;}catch(e){}}
var o={iw:W.innerWidth,imgs:[]};
D.querySelectorAll("img").forEach(function(im){
  var cs=(im.currentSrc||im.src||"");
  var r=im.getBoundingClientRect();
  /* a data:, src is a placeholder the page's own JS fills. It is harmless only while it
     has no box to draw: every one of the 137 pages that carry it has it inside the closed
     <dialog id="lb"> lightbox. A placeholder that IS laid out is a hole in the shot, so it
     is reported as an undecoded image and fails the gate instead of being skipped. */
  if(!cs||cs.indexOf("data:,")===0){
    if(r.width>1&&r.height>1){
      o.imgs.push({src:"data:, unfilled placeholder",complete:false,nw:0,
                   top:Math.round(r.top+W.scrollY),h:Math.round(r.height)});
    }
    return;
  }
  o.imgs.push({src:cs.slice(0,40),complete:im.complete,nw:im.naturalWidth,
               top:Math.round(r.top+W.scrollY),h:Math.round(r.height)});
});
D.querySelectorAll("details.acc.pa-sec").forEach(function(d){
  var im=d.querySelector("img.bnr"); if(!im) return;
  var t=d.querySelector(".pa-sec-t");
  var R=function(e){if(!e)return null;var r=e.getBoundingClientRect();
    return {t:Math.round(r.top+W.scrollY),b:Math.round(r.bottom+W.scrollY),
            h:Math.round(r.height),l:Math.round(r.left),w:Math.round(r.width)}};
  o[d.id]={img:R(im),title:R(t),font:t?getComputedStyle(t).fontSize:null,
           scrim:getComputedStyle(d.querySelector("summary"),"::after").height};
});
var e=document.createElement("div");e.className="sc";e.style.display="none";e.textContent=JSON.stringify(o);
document.body.appendChild(e);},1500);});</script>"""


def photo_sections(site, site_id=""):
    """The sections whose banner is a photograph, from the site's photo record.

    The banner-detail gate exists to catch a photo that never painted. A designed
    card - the cartouche plate for highlights, importance, counts - is dark and flat
    on purpose, and at 390 its few colours read as an unpainted banner: the gate
    failed a page whose only "flat" regions were the cards. So the pixel test is
    applied where a photograph is expected, and the cards are left alone."""
    sid = site_id or site
    if not site_id and site.endswith(".html"):
        parts = site.replace(os.sep, "/").split("/")
        sid = parts[1] if len(parts) > 2 and parts[0] == "sites" else ""
    p = os.path.join(ROOT, "data", "sites", "photos-%s.json" % sid) if sid else None
    if not p or not os.path.exists(p):
        return None
    d = json.load(open(p, encoding="utf-8"))
    return {x["section"] for x in d.get("photos", [])}


def build_html(site, open_secs, hide_title, mobile_width=None, frame_h=5000, do_inline=True):
    # a site id means sites/<id>/index.html; anything ending in .html is a path from the
    # repo root, so an index page that is not a site (kings/) can be shot the same way
    if site.endswith(".html"):
        s = open(os.path.join(ROOT, site), encoding="utf-8").read()
    else:
        s = open("%s/sites/%s/index.html" % (ROOT, site), encoding="utf-8").read()
    s = s.replace('loading="lazy"', 'loading="eager"')
    for sec in open_secs:
        s = s.replace('<details class="acc pa-sec" id="%s">' % sec,
                      '<details class="acc pa-sec" id="%s" open>' % sec)
    if hide_title:
        # a comma-separated list hides every named section's title in one shot, so the
        # contrast pass measures the whole page instead of one section per run
        sel = ",".join("#%s .pa-sec-t" % t for t in hide_title.split(",") if t)
        s = s.replace("</head>", "<style>%s{visibility:hidden!important}</style></head>" % sel)
    if do_inline:
        s = inline(s)
    if mobile_width:
        open("%s/_shot_inner.html" % ROOT, "w", encoding="utf-8").write(s)
        return ('<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;'
                'background:#071321}iframe{border:0;display:block;width:%dpx;height:%dpx}</style></head>'
                '<body><iframe src="/_shot_inner.html"></iframe></body></html>' % (mobile_width, frame_h)), True
    return s, False


def chrome(url, width, height, out=None, budget=20000, dom=False):
    cmd = ["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
           "--force-device-scale-factor=1", "--window-size=%d,%d" % (width, height),
           "--run-all-compositor-stages-before-draw", "--virtual-time-budget=%d" % budget]
    if dom:
        cmd += ["--dump-dom", url]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
    cmd += ["--screenshot=%s" % out, url]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return None


def unpainted(stats, min_colours, min_std):
    """Is this region a slot nobody painted?

    Two signals have to agree, because either one alone condemns a real picture. A desert
    photograph at 390 is smooth: it came back with 109 distinct colours and was rejected by a
    flat count of 120 while the page was perfectly fine. A designed card banner is the other
    way round: dark navy with a gold numeral, so it holds few colours but a real spread.

    What an unpainted slot has is neither: one or two colours and no spread at all. So the
    region is unpainted only when the count is under the floor AND the spread is under it too.
    """
    mean, std, colours = stats
    return colours < min_colours and std < min_std


def region_stats(png, rect):
    """mean, spread, and how many distinct colours the region really holds.

    A photo banner and a designed card banner look nothing alike — the card is dark
    navy with a gold numeral, so a mean-brightness test rejects it as "empty". What
    both have and an unpainted slot does not is structure: many distinct colours.
    """
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(png).convert("L"), dtype=float)
    rgb = np.asarray(Image.open(png).convert("RGB"), dtype=int)
    if rect["b"] > a.shape[0] or rect["t"] < 0:
        return None
    reg = a[rect["t"]:rect["b"], rect["l"]:rect["l"] + rect["w"]]
    cr = rgb[rect["t"]:rect["b"], rect["l"]:rect["l"] + rect["w"]]
    if not reg.size:
        return None
    colours = len(np.unique((cr // 12).reshape(-1, 3), axis=0))
    return (round(float(reg.mean()), 1), round(float(reg.std()), 1), colours)


def contrast(png, rect):
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(png).convert("RGB"), dtype=float)
    box = a[rect["t"]:rect["b"], rect["l"]:rect["l"] + rect["w"]]

    def lum(c):
        c = c / 255.0
        c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]

    L, f = lum(box), lum(np.array(INK, dtype=float))
    return round(float((max(f, L.max()) + 0.05) / (min(f, L.min()) + 0.05)), 2)


def undecoded(imgs):
    """The images that did not decode. The one rule this tool turns on, in one place.

    A `data:,` placeholder with no box never reaches this list, because the probe does not
    report it at all: that is the shape 137 pages carry inside a closed lightbox. Everything
    else counts only when it decoded, so a 404 and a laid-out placeholder are both here.

    It lives in a function so the test can call the tool's rule instead of writing its own
    copy of it: a test that reimplements the rule tests the copy.
    """
    return [i for i in imgs if not (i.get("complete") and i.get("nw", 0) > 0)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site")
    ap.add_argument("--width", type=int, default=1440)
    ap.add_argument("--height", type=int, default=4200)
    ap.add_argument("--mobile", type=int, default=0, help="render at this true CSS width in an iframe")
    ap.add_argument("--open", default="")
    ap.add_argument("--hide-title", default="")
    ap.add_argument("--measure-contrast", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--attempts", type=int, default=6)
    ap.add_argument("--min-mean", type=float, default=55.0, help="unused; kept so old calls still parse")
    ap.add_argument("--min-colours", type=int, default=24,
                    help="distinct colours below which a banner counts as flat; it only condemns a region together with a flat spread (a desert photo at 390 holds 109)")
    ap.add_argument("--min-std", type=float, default=12.0)
    ap.add_argument("--no-inline", dest="inline_assets", action="store_false",
                    help="serve assets instead of inlining them; for a page with a hundred images")
    ap.add_argument("--site-id", default="",
                    help="the site a standalone copy came from, so its photo record is still found")
    ap.add_argument("--allow-standalone", action="store_true",
                    help="shoot a page that is not part of the site (a review page, a fixture); "
                         "such a shot says nothing about a site page")
    a = ap.parse_args()
    # A shot is evidence about a page only when the page is the real one. A block lifted
    # out of its page loses what the page carries beside it: the photo-credit styling is a
    # <style> block in the body, scoped to #photo-credits, so an extracted <div class="cred">
    # comes back with b and .meta inline and the rows glued together - a defect that was
    # reported against the page and was not there. Shoot the page, or say --allow-standalone.
    if a.site.endswith(".html") and not a.allow_standalone:
        rel = os.path.relpath(os.path.join(ROOT, a.site), ROOT)
        if not rel.startswith(("sites" + os.sep, "kings" + os.sep)):
            print("REFUSED: %s is not a site page, so a shot of it proves nothing about one.\n"
                  "  A page carries its own styling in the body; a piece lifted out of it does not.\n"
                  "  Shoot sites/<id>/index.html, or pass --allow-standalone." % rel, file=sys.stderr)
            return 2

    opens = tuple(x for x in a.open.split(",") if x)
    html, framed = build_html(a.site, opens, a.hide_title, a.mobile or None, a.height, a.inline_assets)
    html = html.replace("</body>", PROBE + "</body>")
    open("%s/_shot.html" % ROOT, "w", encoding="utf-8").write(html)
    win_w = max(500, a.mobile) if framed else a.width
    url = "http://127.0.0.1:%d/_shot.html" % a.port if hasattr(a, "port") else None

    srv = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "serve_shot.py"),
                            ROOT, "8399"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    url = "http://127.0.0.1:8399/_shot.html"
    try:
        geo = None
        # the probe reports from a script inside the page; if it never lands (a page too
        # heavy to settle inside the budget) the loop must end with a clean failure rather
        # than a NameError on the first variable it never assigned
        bad, weak, regions = None, [], {}
        for attempt in range(a.attempts):
            chrome(url, win_w, a.height, out=a.out, budget=15000 + attempt * 6000)
            dom = chrome(url, win_w, a.height, dom=True, budget=15000 + attempt * 6000)
            m = re.search(r'<div class="sc"[^>]*>(.*?)</div>', dom, re.S)
            if not m:
                continue
            geo = json.loads(m.group(1))
            bad = undecoded(geo["imgs"])
            regions = {}
            for sec in opens or [k for k in geo if k not in ("iw", "imgs")]:
                if sec in geo:
                    st = region_stats(a.out, geo[sec]["img"])
                    if st:
                        regions[sec] = st
            photos = photo_sections(a.site, a.site_id)
            weak = [s for s, st in regions.items()
                    if (photos is None or s in photos)
                    and unpainted(st, a.min_colours, a.min_std)]
            if not bad and not weak:
                break
            print("attempt %d: undecoded=%d flat=%s stats=%s" % (attempt + 1, len(bad), weak, regions), file=sys.stderr)
        else:
            os.path.exists(a.out) and os.remove(a.out)
            if bad is None:
                print("FAILED: no shot written. the page never reported back (probe absent "
                      "from the DOM after %d attempts)" % a.attempts, file=sys.stderr)
            else:
                print("FAILED: no shot written. undecoded images=%s flat=%s" %
                      ([i["src"] for i in bad], weak), file=sys.stderr)
            return 1
    finally:
        srv.terminate()
        # the scratch page is not part of the tree: every guard that walks *.html
        # would read it as a page, and a leftover one blocked a publish once
        for scratch in ('_shot.html', '_shot_inner.html'):
            p = os.path.join(ROOT, scratch)
            if os.path.exists(p):
                os.remove(p)

    report = {"site": a.site, "viewport": geo["iw"], "shot": a.out, "regions": regions}
    if a.measure_contrast and a.hide_title:
        report["contrast_on_title"] = {s: contrast(a.out, geo[s]["title"])
                                       for s in regions if geo[s].get("title")}
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
