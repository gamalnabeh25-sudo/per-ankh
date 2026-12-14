"""Section banners: 4 distinct motifs per site, gold frame + ankh + rule,
no text, no badge, no bottom band. Title lives in HTML over the image.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, "/tmp/pa/build")
from make_banners import MOTIF_VARIANTS, DEFS  # noqa: E402

ROOT = "/tmp/pa"
WORK = "/tmp/banners3"
CHROME = "/usr/bin/google-chrome"
W, H = 1000, 667

ANKH = ('<svg class="ankh" viewBox="0 0 120 170" aria-hidden="true">'
        '<ellipse cx="60" cy="44" rx="26" ry="33" fill="none" stroke="url(#gold)" stroke-width="12"/>'
        '<rect x="51" y="72" width="18" height="90" fill="url(#gold)"/>'
        '<rect x="10" y="86" width="100" height="18" fill="url(#gold)"/>'
        '</svg>')

TPL = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{w}px;height:{h}px;overflow:hidden}}
body{{background:#0a0906;position:relative}}
.base{{position:absolute;inset:0;background:
  radial-gradient(120% 90% at 50% 6%, #5c4320 0%, #2a1d0f 40%, #120d07 72%, #080604 100%)}}
.motif{{position:absolute;inset:0;width:{w}px;height:{h}px}}
.vig{{position:absolute;inset:0;background:radial-gradient(120% 100% at 50% 42%, rgba(0,0,0,0) 40%, rgba(0,0,0,.5) 78%, rgba(0,0,0,.86) 100%)}}
.scrim{{position:absolute;left:0;right:0;bottom:0;height:230px;background:linear-gradient(180deg,rgba(6,5,3,0),rgba(6,5,3,.86))}}
.frame{{position:absolute;inset:12px;border:1.5px solid rgba(226,180,87,.5);border-radius:10px}}
.saw{{position:absolute;left:12px;right:12px;height:10px;
  background:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 20 12%22%3E%3Cpath d=%22M0 0L10 12L20 0Z%22 fill=%22%23e2b457%22/%3E%3C/svg%3E") 0 0/20px 12px repeat-x;opacity:.22}}
.saw.b{{bottom:12px}}
.mark{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}}
.mark .line{{height:2px;flex:1;background:linear-gradient(90deg,rgba(226,180,87,0),rgba(226,180,87,.8) 12%,rgba(226,180,87,.8) 88%,rgba(226,180,87,0))}}
.ankh{{width:70px;height:99px;flex:none;filter:drop-shadow(0 0 16px rgba(226,180,87,.3))}}
</style></head><body>
<div class="base"></div>
{motif}
<div class="vig"></div><div class="scrim"></div>
<div class="frame"></div><div class="saw b"></div>
<svg width="0" height="0" style="position:absolute"><defs>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffeeb8"/><stop offset=".5" stop-color="#e2b457"/><stop offset="1" stop-color="#a9781f"/></linearGradient>
</defs></svg>
<div class="mark"><div class="line"></div>{ankh}<div class="line"></div></div>
</body></html>"""


def motif_svg(kind, i):
    frag = MOTIF_VARIANTS[kind][i % len(MOTIF_VARIANTS[kind])]
    return ('<svg class="motif" viewBox="0 0 1000 667" preserveAspectRatio="xMidYMax slice">'
            + DEFS + frag + '</svg>')


def render(site_id, kind, sections):
    outdir = "%s/sites/%s/banners" % (ROOT, site_id)
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    from PIL import Image
    n_done = 0
    for n, sec in enumerate(sections):
        sid = sec["id"]
        html = TPL.format(w=W, h=H, motif=motif_svg(kind, n), ankh=ANKH)
        src = "%s/%s.html" % (WORK, sid)
        open(src, "w", encoding="utf-8").write(html)
        png = "%s/%s.png" % (WORK, sid)
        subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu",
                        "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--window-size=%d,%d" % (W, H),
                        "--screenshot=%s" % png, "file://" + src],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        im = Image.open(png).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H))
        base = "%s/%s" % (outdir, sid)
        im.save(base + ".webp", "WEBP", quality=88)
        for wpx in (1000, 720, 400):
            im.resize((wpx, round(H * wpx / W))).save("%s.%d.webp" % (base, wpx), "WEBP", quality=86)
        n_done += 1
    return n_done


if __name__ == "__main__":
    plan = {"01-hdbh-algyzh": "pyramid", "07-bny-hsn": "cliff"}
    total = 0
    for sid in sys.argv[1:] or list(plan):
        rec = json.load(open("%s/data/sites/%s.json" % (ROOT, sid), encoding="utf-8"))
        total += render(sid, plan[sid], rec["sections"])
        print(sid, "done")
    print("total", total)
