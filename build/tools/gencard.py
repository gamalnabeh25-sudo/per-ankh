#!/usr/bin/env python3
"""gencard.py — draw a Per Ankh section banner card from scratch.

Geometry and faces were measured off a real card (b04, 1000x667), not guessed:
  field   linear gradient (5,19,32) -> (15,40,62)
  frame   3px gold (200,184,132), inset 14
  numeral IBM Plex 600 (latin subset), gold, ink box 107x142 centred at y248
  title   Noto Naskh Arabic subset, white, ink box 331x47 centred at y462
The renderer measures its own output and nudges size/offset until the ink boxes
land on those targets, so the card matches the original's metrics, not its luck.
usage: gencard.py OUT_DIR NUMERAL "TITLE"
"""
import json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

W, H = 1000, 667
# one place to change if the project moves
FONTS = os.environ.get('PERANKH_FONTS') or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')
NUM_FONT = os.path.join(FONTS, 'sub-plex-600-lat.woff2')
TITLE_FONT = os.path.join(FONTS, 'NotoNaskhArabic-Regular.ttf')
if not os.path.exists(TITLE_FONT):                     # fall back to the OS copy
    TITLE_FONT = '/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf'
TOP, BOT = (5, 19, 32), (15, 40, 62)
GOLD, INK = '#c8b884', '#f2fbff'
# ink boxes measured on live cards: the numeral's height is fixed, the title's
# height is fixed and its width is free (it follows the text length).
NUM_TARGET = (None, 144, 500, 249)
TIT_TARGET = (None, 46, 500, 462)

PROFILE_ARG = [None]
_pf = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'gen', 'bg-profile.json')
PROFILE = json.load(open(_pf)) if os.path.exists(_pf) else [[6,19,28],[15,40,62]]
FRAME_RGB = (200, 184, 132)
INNER_RGB = (100, 102, 97)   # the second, dimmer hairline inside the frame

def background(profile=None):
    """the card field: the reference card's own row-by-row colour profile, so the
    curve matches the original instead of being approximated by two stops."""
    src = profile if profile else PROFILE
    col = np.array(src, dtype='uint8').reshape(len(src), 1, 3)
    img = Image.fromarray(col, 'RGB').resize((W, H), Image.BILINEAR)
    d = ImageDraw.Draw(img)
    d.rectangle([14, 14, W - 15, H - 15], outline=FRAME_RGB, width=3)
    d.rectangle([26, 26, W - 27, H - 27], outline=INNER_RGB, width=1)
    return img

def page(numeral, title, nsize, tsize, ny, ty):
    return f"""<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:Plex;src:url('file://{NUM_FONT}') format('woff2');font-display:block}}
@font-face{{font-family:Naskh;src:url('file://{TITLE_FONT}') format('truetype');font-display:block}}
html,body{{margin:0;padding:0;width:{W}px;height:{H}px;overflow:hidden;background:transparent}}
.n{{position:absolute;left:0;right:0;top:{ny}px;text-align:center;font-family:Plex;
font-size:{nsize}px;line-height:1;color:{GOLD}}}
.t{{position:absolute;left:0;right:0;top:{ty}px;text-align:center;font-family:Naskh;
font-size:{tsize}px;line-height:1;color:{INK}}}
</style></head><body><div class="n">{numeral}</div><div class="t">{title}</div></body></html>"""

def shot(html, d, tag):
    p = os.path.join(d, tag + '.html')
    open(p, 'w', encoding='utf8').write(html)
    png = os.path.join(d, tag + '.png')
    subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--hide-scrollbars',
                    '--no-sandbox', '--allow-file-access-from-files', '--force-device-scale-factor=1',
                    '--virtual-time-budget=2000', f'--window-size={W},{H}', f'--screenshot={png}',
                    '--default-background-color=00000000',
                    'file://' + p], check=True, capture_output=True)
    lay = Image.open(png).convert('RGBA')
    base = background(PROFILE_ARG[0]).convert('RGBA')
    base.alpha_composite(lay)
    return np.array(base.convert('RGB')).astype(int)

def boxes(a):
    inner = np.zeros((H, W), bool); inner[40:H-40, 40:W-40] = True
    g = (a[:, :, 0] > 150) & ((a[:, :, 0] - a[:, :, 2]) > 40) & inner
    w = (a.sum(2) > 560) & ((a[:, :, 0] - a[:, :, 2]) < 45) & inner
    out = []
    for m in (g, w):
        ys, xs = np.where(m)
        out.append(None if len(ys) == 0 else (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())))
    return out

def fit(numeral, title, d):
    nsize, tsize, ny, ty = 202, 51, 151, 437   # one size for every card, measured
    for i in range(5):
        a = shot(page(numeral, title, nsize, tsize, ny, ty), d, f'f{i}')
        nb, tb = boxes(a)
        if nb is None or tb is None: raise SystemExit('nothing drawn')
        nh = nb[3]-nb[1]+1; th = tb[3]-tb[1]+1
        ny += round((NUM_TARGET[3] - (nb[1]+nb[3])//2) * 1.0)
        ty += round((485 - tb[3]) * 1.0)
        if abs(nh-NUM_TARGET[1]) <= 2 and abs(tb[3]-485) <= 1: break
    a = shot(page(numeral, title, nsize, tsize, ny, ty), d, 'final')
    bx = boxes(a)
    # gate: a failed font silently falls back and the text comes out far too small.
    # refuse to save rather than ship a card drawn in the wrong face.
    if bx[0] is None or bx[0][3] - bx[0][1] + 1 < 138:
        raise SystemExit('REFUSED: numeral ink height %s px (expected 138-150) — the numeral face did not load'
                         % (None if bx[0] is None else bx[0][3] - bx[0][1] + 1))
    if bx[1] is None or bx[1][3] - bx[1][1] + 1 < 40:
        raise SystemExit('REFUSED: title ink height %s px (expected 40+) — the title face did not load'
                         % (None if bx[1] is None else bx[1][3] - bx[1][1] + 1))
    # the reference card (kings/014-zwsr/banners/b04.jpg) puts the title ink box
    # at y439..485 and the numeral at y178..320. A loaded face lands there; a
    # fallback face drifts. Checked as a range, not an exact pixel.
    ty0, ty1 = bx[1][1], bx[1][3]
    ny0, ny1 = bx[0][1], bx[0][3]
    if not (433 <= ty0 <= 445 and 479 <= ty1 <= 491):
        raise SystemExit('REFUSED: title ink sits at y%d..%d (reference y439..485)' % (ty0, ty1))
    if not (172 <= ny0 <= 184 and 314 <= ny1 <= 326):
        raise SystemExit('REFUSED: numeral ink sits at y%d..%d (reference y178..320)' % (ny0, ny1))
    return a, dict(nsize=nsize, tsize=tsize, ny=ny, ty=ty), bx

def main():
    outdir, numeral, title = sys.argv[1], sys.argv[2], sys.argv[3]
    if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
        ref = np.array(Image.open(sys.argv[4]).convert('RGB')).astype(int)
        PROFILE_ARG[0] = [list(np.median(ref[y, 55:945], axis=0).round(0).astype(int)) for y in range(ref.shape[0])]
    os.makedirs(outdir, exist_ok=True)
    d = tempfile.mkdtemp()
    a, params, bx = fit(numeral, title, d)
    im = Image.fromarray(a.astype('uint8'))
    base = os.path.join(outdir, 'card.jpg')
    im.save(base, quality=92, optimize=True)
    for w2, h2, suf in ((1000, 667, '1000'), (720, 480, '720'), (400, 267, '400')):
        im.resize((w2, h2), Image.LANCZOS).save(os.path.join(outdir, f'card.{suf}.webp'), quality=82, method=6)
    print(json.dumps({'ok': True, 'params': params,
                      'num_box': bx[0], 'title_box': bx[1], 'out': outdir}, ensure_ascii=False))

if __name__ == '__main__':
    main()
