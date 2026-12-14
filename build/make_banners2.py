"""Narmer-treatment section banners: real photo when available, otherwise a
temporary decorated plate. Gold ankh + rule inside the image (same as
kings/001-narmr/banners/*). No title, no number, no badge, no bottom band:
the page puts the title over the image with the system gradient.
"""
import json
import os
import subprocess
import sys

ROOT = "/tmp/pa"
WORK = "/tmp/banners2"
CHROME = "/usr/bin/google-chrome"
W, H = 1000, 667

# photo per section id (section_id -> file path) ; empty means temporary plate
PHOTO = {}

ANKH = ('<svg class="ankh" viewBox="0 0 120 170" aria-hidden="true">'
        '<ellipse cx="60" cy="44" rx="26" ry="33" fill="none" stroke="url(#gold)" stroke-width="12"/>'
        '<rect x="51" y="72" width="18" height="90" fill="url(#gold)"/>'
        '<rect x="10" y="86" width="100" height="18" fill="url(#gold)"/>'
        '</svg>')

TPL = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{w}px;height:{h}px;overflow:hidden}}
body{{background:#0a0906;position:relative;font-family:sans-serif}}
.photo{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.plate{{position:absolute;inset:0;background:
  radial-gradient(120% 90% at 50% 8%, #5c4320 0%, #2c1f10 38%, #120d07 70%, #080604 100%);}}
.tex{{position:absolute;inset:0;opacity:.28;mix-blend-mode:overlay}}
.vig{{position:absolute;inset:0;background:radial-gradient(120% 100% at 50% 45%, rgba(0,0,0,0) 42%, rgba(0,0,0,.55) 78%, rgba(0,0,0,.85) 100%)}}
.frame{{position:absolute;inset:12px;border:1.5px solid rgba(226,180,87,.45);border-radius:10px}}
.saw{{position:absolute;left:12px;right:12px;height:10px;
  background:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 20 12%22%3E%3Cpath d=%22M0 0L10 12L20 0Z%22 fill=%22%23e2b457%22/%3E%3C/svg%3E") 0 0/20px 12px repeat-x;opacity:.22}}
.saw.b{{bottom:12px}}
.mark{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}}
.mark .line{{height:2px;flex:1;background:linear-gradient(90deg,rgba(226,180,87,0),rgba(226,180,87,.85) 12%,rgba(226,180,87,.85) 88%,rgba(226,180,87,0))}}
.ankh{{width:76px;height:108px;flex:none;filter:drop-shadow(0 0 18px rgba(226,180,87,.35))}}
</style></head><body>
{photo}
<div class="plate"></div>
<svg class="tex" xmlns="http://www.w3.org/2000/svg"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#n)" opacity=".6"/></svg>
<div class="vig"></div>
<div class="frame"></div><div class="saw b"></div>
<svg width="0" height="0" style="position:absolute"><defs>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffeeb8"/><stop offset=".5" stop-color="#e2b457"/><stop offset="1" stop-color="#a9781f"/></linearGradient>
</defs></svg>
<div class="mark"><div class="line"></div>{ankh}<div class="line"></div></div>
</body></html>"""


def render(site_id, sections):
    outdir = "%s/sites/%s/banners" % (ROOT, site_id)
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    written = []
    for n, sec in enumerate(sections, 1):
        sid = sec["id"]
        photo = PHOTO.get(sid)
        ph = ('<img class="photo" src="file://%s" alt="">' % photo) if photo else ""
        html = TPL.format(w=W, h=H, photo=ph, ankh=ANKH)
        src = "%s/%s.html" % (WORK, sid)
        open(src, "w", encoding="utf-8").write(html)
        png = "%s/%s.png" % (WORK, sid)
        subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu",
                        "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--window-size=%d,%d" % (W, H),
                        "--screenshot=%s" % png, "file://" + src],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        from PIL import Image
        im = Image.open(png).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H))
        base = "%s/%s" % (outdir, sid)
        im.save(base + ".webp", "WEBP", quality=88)
        for wpx in (1000, 720, 400):
            im.resize((wpx, round(H * wpx / W))).save("%s.%d.webp" % (base, wpx), "WEBP", quality=86)
        written.append(base + ".webp")
    return written


if __name__ == "__main__":
    total = 0
    for sid in sys.argv[1:] or ["01-hdbh-algyzh", "07-bny-hsn"]:
        rec = json.load(open("%s/data/sites/%s.json" % (ROOT, sid), encoding="utf-8"))
        files = render(sid, rec["sections"])
        total += len(files)
        print("%s: %d banners" % (sid, len(files)))
    print("total", total)
