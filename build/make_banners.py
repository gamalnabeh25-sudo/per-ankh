"""Draw one section banner per section (title inside the banner) and export webp sizes."""
import json
import os
import re
import subprocess
import sys
from PIL import Image

ROOT = "/tmp/pa"
WORK = "/tmp/banners"
CHROME = "/usr/bin/google-chrome"

MOTIF = {
    "pyramid": """
      <svg class="motif" viewBox="0 0 1000 667" preserveAspectRatio="xMidYMax slice">
        <defs>
          <linearGradient id="pg1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a6230"/><stop offset="1" stop-color="#120c06"/></linearGradient>
          <linearGradient id="pg2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a5626"/><stop offset="1" stop-color="#0f0a05"/></linearGradient>
          <linearGradient id="pg3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6b4a20"/><stop offset="1" stop-color="#0c0804"/></linearGradient>
        </defs>
        <rect x="0" y="596" width="1000" height="71" fill="#0a0704"/>
        <polygon points="140,600 262,436 384,600" fill="url(#pg3)"/>
        <polygon points="262,436 262,600 384,600" fill="#000" opacity=".25"/>
        <polygon points="352,600 540,398 728,600" fill="url(#pg1)"/>
        <polygon points="540,398 540,600 728,600" fill="#000" opacity=".22"/>
        
        <polygon points="700,600 816,424 932,600" fill="url(#pg2)"/>
        <polygon points="816,424 816,600 932,600" fill="#000" opacity=".28"/>
        
        <ellipse cx="545" cy="600" rx="520" ry="26" fill="#e2b457" opacity=".10"/>
      </svg>""",
    "cliff": """
      <svg class="motif" viewBox="0 0 1000 667" preserveAspectRatio="xMidYMax slice">
        <defs>
          <linearGradient id="cl1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a6230"/><stop offset="1" stop-color="#100b05"/></linearGradient>
        </defs>
        <path d="M0 600 L0 452 L96 424 L188 448 L286 402 L392 438 L470 392 L566 430 L664 388 L764 428 L862 394 L1000 420 L1000 600 Z" fill="url(#cl1)"/>
        <path d="M0 452 L96 424 L188 448 L286 402 L392 438 L470 392 L566 430 L664 388 L764 428 L862 394 L1000 420" fill="none" stroke="#e2b457" stroke-opacity=".35" stroke-width="2"/>
        <rect x="0" y="598" width="1000" height="69" fill="#0a0704"/>
        <ellipse cx="500" cy="600" rx="520" ry="24" fill="#e2b457" opacity=".09"/>
      </svg>""",
}


MOTIF_VARIANTS = {
 "pyramid": [
  '<polygon points="140,600 262,436 384,600" fill="url(#pg3)"/><polygon points="352,600 540,398 728,600" fill="url(#pg1)"/><polygon points="700,600 816,424 932,600" fill="url(#pg2)"/>',
  '<polygon points="120,600 300,340 480,600" fill="url(#pg1)"/><polygon points="300,340 300,600 480,600" fill="#000" opacity=".2"/><polygon points="470,600 640,452 810,600" fill="url(#pg2)"/><polygon points="800,600 900,500 1000,600" fill="url(#pg3)"/>',
  '<g fill="url(#pg2)"><rect x="120" y="470" width="46" height="130" rx="4"/><rect x="200" y="470" width="46" height="130" rx="4"/><rect x="280" y="470" width="46" height="130" rx="4"/><rect x="420" y="440" width="60" height="160" rx="4"/><rect x="520" y="440" width="60" height="160" rx="4"/><rect x="640" y="470" width="46" height="130" rx="4"/><rect x="720" y="470" width="46" height="130" rx="4"/><rect x="800" y="470" width="46" height="130" rx="4"/></g><rect x="90" y="440" width="820" height="18" fill="url(#pg1)"/><rect x="90" y="590" width="820" height="14" fill="url(#pg1)"/>',
  '<g fill="url(#pg3)"><rect x="110" y="540" width="230" height="60" rx="3"/><rect x="380" y="540" width="230" height="60" rx="3"/><rect x="650" y="540" width="230" height="60" rx="3"/></g><g fill="url(#pg2)"><rect x="110" y="500" width="160" height="42" rx="3"/><rect x="380" y="500" width="160" height="42" rx="3"/><rect x="650" y="500" width="160" height="42" rx="3"/></g>',
 ],
 "cliff": [
  '<path d="M0 600 L0 452 L96 424 L188 448 L286 402 L392 438 L470 392 L566 430 L664 388 L764 428 L862 394 L1000 420 L1000 600 Z" fill="url(#cl1)"/><path d="M0 452 L96 424 L188 448 L286 402 L392 438 L470 392 L566 430 L664 388 L764 428 L862 394 L1000 420" fill="none" stroke="#e2b457" stroke-opacity=".35" stroke-width="2"/>',
  '<g fill="url(#cl1)"><rect x="150" y="380" width="700" height="220" rx="6"/></g><g fill="#0a0704"><rect x="230" y="470" width="70" height="130" rx="35 35 0 0"/><rect x="420" y="450" width="80" height="150" rx="40 40 0 0"/><rect x="640" y="470" width="70" height="130" rx="35 35 0 0"/></g><rect x="150" y="360" width="700" height="26" fill="url(#cl1)"/>',
  '<g stroke="#e2b457" stroke-opacity=".35" fill="none" stroke-width="2"><path d="M60 600 q40 -120 0 -220"/><path d="M140 600 q40 -140 0 -260"/><path d="M900 600 q-40 -120 0 -220"/><path d="M820 600 q-40 -140 0 -260"/></g><path d="M0 600 L0 500 L1000 470 L1000 600 Z" fill="url(#cl1)"/>',
  '<path d="M0 600 L0 470 L140 440 L300 470 L460 430 L620 466 L780 428 L1000 460 L1000 600 Z" fill="url(#cl1)"/><g fill="#0a0704"><rect x="330" y="500" width="60" height="100" rx="4"/><rect x="470" y="486" width="66" height="114" rx="4"/><rect x="620" y="500" width="60" height="100" rx="4"/></g>',
 ],
}

DEFS = ('<defs>'
 '<linearGradient id="pg1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a6230"/><stop offset="1" stop-color="#120c06"/></linearGradient>'
 '<linearGradient id="pg2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a5626"/><stop offset="1" stop-color="#0f0a05"/></linearGradient>'
 '<linearGradient id="pg3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6b4a20"/><stop offset="1" stop-color="#0c0804"/></linearGradient>'
 '<linearGradient id="cl1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5a3f1c"/><stop offset="1" stop-color="#100b05"/></linearGradient>'
 '</defs>')


def motif_svg(kind, i):
    frag = MOTIF_VARIANTS[kind][i % len(MOTIF_VARIANTS[kind])]
    return ('<svg class="motif" viewBox="0 0 1000 667" preserveAspectRatio="xMidYMax slice">' + DEFS + frag +
            '<rect x="0" y="596" width="1000" height="71" fill="#0a0704"/>'
            '<ellipse cx="500" cy="600" rx="520" ry="24" fill="#e2b457" opacity=".09"/></svg>')

TPL = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>
@font-face{{font-family:amiri;src:url("file://{root}/assets/fonts/amiri-700.woff2") format("woff2");font-weight:700}}
@font-face{{font-family:naskh;src:url("file://{root}/assets/fonts/noto-naskh-var.woff2") format("woff2");font-weight:400 800}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1000px;height:667px;overflow:hidden}}
body{{background:#0b0905;font-family:naskh,serif;position:relative}}
.bg{{position:absolute;inset:0;background:
  radial-gradient(120% 80% at 50% -10%, #6b4c1e 0%, #33230e 34%, #150f07 66%, #0a0704 100%);}}
.shaft{{position:absolute;left:50%;top:-40%;width:520px;height:130%;transform:translateX(-50%) rotate(0deg);
  background:linear-gradient(180deg, rgba(255,225,160,.22), rgba(255,225,160,.05) 45%, rgba(255,225,160,0) 75%);
  filter:blur(6px)}}
.glow{{position:absolute;left:50%;top:44%;width:820px;height:460px;transform:translate(-50%,-50%);
  background:radial-gradient(closest-side, rgba(226,180,87,.26), rgba(226,180,87,0) 72%);}}
.grain{{position:absolute;inset:0;opacity:.18;mix-blend-mode:overlay}}
.motif{{position:absolute;inset:0;width:1000px;height:667px}}
.frame{{position:absolute;inset:14px;border:2px solid rgba(226,180,87,.62);border-radius:12px}}
.frame:before{{content:"";position:absolute;inset:8px;border:1px solid rgba(226,180,87,.26);border-radius:7px}}
.saw{{position:absolute;left:14px;right:14px;height:12px;
  background:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 20 12%22%3E%3Cpath d=%22M0 0L10 12L20 0Z%22 fill=%22%23e2b457%22/%3E%3C/svg%3E") 0 0/20px 12px repeat-x;opacity:.3}}
.saw.t{{top:16px}}
.saw.b{{bottom:16px;transform:scaleY(-1)}}
.mid{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;
  text-align:center;padding:0 92px 90px}}
.scrim{{position:absolute;left:0;right:0;bottom:0;height:190px;background:linear-gradient(180deg,rgba(6,5,3,0),rgba(6,5,3,.88))}}
.kicker{{font-family:naskh;font-size:18px;letter-spacing:.18em;color:#d9b978;margin-bottom:16px;text-shadow:0 2px 10px #000}}
.kicker b{{font-weight:700;color:#f0d28a}}
.rule{{width:150px;height:2px;background:linear-gradient(90deg,transparent,#e2b457,transparent);margin:0 0 20px}}
h1{{font-family:amiri,serif;font-size:{size}px;line-height:1.28;font-weight:700;
  background:linear-gradient(180deg,#fff8de,#eecb84 52%,#b1802a);-webkit-background-clip:text;background-clip:text;
  color:transparent;-webkit-text-fill-color:transparent;
  filter:drop-shadow(0 3px 2px rgba(0,0,0,.95)) drop-shadow(0 8px 26px rgba(0,0,0,.9))}}
.sub{{margin-top:16px;font-family:naskh;font-size:17px;color:#e9d9b6;opacity:.95;text-shadow:0 2px 8px #000}}
.num{{position:absolute;top:34px;inset-inline-start:36px;min-width:42px;height:42px;padding:0 10px;border-radius:999px;
  background:linear-gradient(180deg,#f6dc9a,#c99a3c);color:#150f07;font-family:naskh;font-weight:800;font-size:19px;
  display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(0,0,0,.6)}}
.badge{{position:absolute;bottom:36px;left:50%;transform:translateX(-50%);font-family:naskh;font-size:14px;color:#f0d28a;
  border:1px solid rgba(226,180,87,.65);border-radius:999px;padding:4px 16px;background:rgba(12,9,5,.6)}}
</style></head><body>
<div class="bg"></div><div class="shaft"></div><div class="glow"></div>
{motif}
<svg class="grain" xmlns="http://www.w3.org/2000/svg"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="3"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#n)" opacity=".5"/></svg>
<div class="frame"></div><div class="saw t"></div><div class="saw b"></div>
<div class="mid">
  <div class="kicker"><b>{site}</b> · {kicker}</div>
  <div class="rule"></div>
  <div class="sub">{sub}</div>
</div>
<div class="scrim"></div>
</body></html>"""


def size_for(title):
    n = len(title)
    if n <= 16:
        return 66
    if n <= 24:
        return 56
    if n <= 34:
        return 46
    return 38


def build(site_id, motif, site_label, kicker_label):
    rec = json.load(open("%s/data/sites/%s.json" % (ROOT, site_id), encoding="utf-8"))
    outdir = "%s/sites/%s/banners" % (ROOT, site_id)
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    n = 0
    made = []
    for i, sec in enumerate(rec["sections"], 1):
        n += 1
        sub = sec.get("sub") or ""
        if not sub and sec.get("kicker") and sec.get("kind") != "tomb":
            sub = sec["kicker"]
        if sec.get("kind") == "links" and sec["id"] == "kings":
            sub = "لكل ملك صفحته"
        html = TPL.format(root=ROOT, motif=motif_svg(motif, i), site=site_label, kicker=kicker_label,
                          title=sec["title"], sub=sub, n=str(n), badge=sec.get("badge", "موثّق"),
                          size=size_for(sec["title"]))
        hp = "%s/%s.html" % (WORK, sec["id"])
        open(hp, "w", encoding="utf-8").write(html)
        png = "%s/%s.png" % (WORK, sec["id"])
        subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=1000,667",
                        "--screenshot=%s" % png, "file://" + hp],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        im = Image.open(png).convert("RGB")
        if im.size != (1000, 667):
            im = im.crop((0, 0, 1000, 667))
        im.save("%s/%s.webp" % (outdir, sec["id"]), "WEBP", quality=86, method=6)
        for w in (1000, 720, 400):
            r = im.resize((w, round(w * 667 / 1000)), Image.LANCZOS)
            r.save("%s/%s.%d.webp" % (outdir, sec["id"], w), "WEBP", quality=84, method=6)
        made.append(sec["id"])
    print(site_id, "banners:", len(made))
    return made


if __name__ == "__main__":
    build("01-hdbh-algyzh", "pyramid", "هضبة الجيزة", "GIZA PLATEAU")
    build("07-bny-hsn", "cliff", "بني حسن", "BENI HASAN")
