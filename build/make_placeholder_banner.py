"""The site's own alternative banner, for a section with no verified photo.

Family copied from the banners already on the site (kings/*/banners, the
placeholder kind): dark navy card, thin gold double frame inset, big gold
numeral. Title stays in the page HTML (screen readers, search, text scaling),
so the banner carries the numeral and the status line only.

Used only where a section has no verified photo; the marker
`temporary — awaiting real photo` stays in data/sites/photos-*.json.
"""
import json, os, subprocess, sys, time
from PIL import Image

ROOT = "/tmp/pa"
W, H = 1000, 667
CHROME = "/usr/bin/google-chrome"

def html_for(num):
    """The card's markup on its own, so a batch can render many with one server."""
    return """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<link rel="stylesheet" href="/assets/fonts.css?v=1">
<link rel="stylesheet" href="/assets/pa-standard.css?v=2">
<style>
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:%dpx;height:%dpx;overflow:hidden}
body{background:linear-gradient(180deg,#071522 0%%,#0C1F33 55%%,#10263D 100%%);
  font-family:var(--display);position:relative}
.frame{position:absolute;inset:10px;border:1px solid #C6A15B}
.frame::after{content:"";position:absolute;inset:4px;border:1px solid rgba(198,161,91,.35)}
.num{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
  font-size:210px;font-weight:700;color:#D9BC80;line-height:1;padding-bottom:60px;
  font-variant-numeric:lining-nums;font-feature-settings:"lnum" 1}
.st{position:absolute;left:0;right:0;bottom:150px;text-align:center;
  font-size:22px;color:#8FA3BC;letter-spacing:.02em}
</style></head><body>
<div class="frame"></div>
<div class="num">%s</div>
<div class="st">الصورة قيد الإعداد</div>
</body></html>""" % (W, H, num)


def shoot(src, png):
    """One screenshot of an already-written card page."""
    subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu",
                    "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--window-size=%d,%d" % (W, H), "--virtual-time-budget=4000",
                    "--screenshot=%s" % png,
                    "http://127.0.0.1:8041/%s" % os.path.basename(src)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)


def write_sizes(png, out_dir, sec_id):
    im = Image.open(png).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H))
    base = os.path.join(out_dir, sec_id)
    im.save(base + ".webp", "WEBP", quality=88, method=6)
    for w in (1000, 720, 400):
        im.resize((w, round(H * w / W)), Image.LANCZOS).save("%s.%d.webp" % (base, w), "WEBP", quality=88, method=6)
    return im.size


def build(site, sec_id, num, out_dir):
    html = html_for(num)
    src = os.path.join(ROOT, "_ph_%s.html" % sec_id)
    open(src, "w", encoding="utf-8").write(html)
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8041"], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    png = "/tmp/ph_%s.png" % sec_id
    try:
        shoot(src, png)
    finally:
        srv.terminate()
    size = write_sizes(png, out_dir, sec_id)
    print("placeholder banner ->", os.path.join(out_dir, sec_id) + ".webp", size)

if __name__ == "__main__":
    build("01-hdbh-algyzh", sys.argv[1] if len(sys.argv) > 1 else "workers",
          sys.argv[2] if len(sys.argv) > 2 else "9",
          os.path.join(ROOT, "sites/01-hdbh-algyzh/banners"))
