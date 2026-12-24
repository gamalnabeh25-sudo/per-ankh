"""Read the section number a banner card prints, from its own pixels.

The cards are stamped, not typeset at render time: the same number at the same ink height is
pixel-identical across pages. The numeral is the only gold ink in the middle band of the card
(the frame sits outside it), so the reader is: mask the gold, cut the band, split the mask on
empty columns, and match each glyph against the ten digit templates in
build/card_numeral_templates.json.

Nothing here trusts build/cards-manifest.json: the manifest records what the generator was told,
this reads what the card actually shows.
"""
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, 'card_numeral_templates.json')
BAND = (140, 360, 300, 700)      # y0, y1, x0, x1 — the numeral band on a 1000x667 card
NORM_H = 143                     # every glyph is compared at this ink height

_cache = {}


def _templates():
    if not _cache:
        raw = json.load(open(TEMPLATES, encoding='utf-8'))
        _cache.update({d: _rows_to_mask(v) for d, v in raw.items()})
    return _cache


def _rows_to_mask(rows):
    return np.array([[c == '1' for c in row] for row in rows], bool)


def gold(img):
    a = np.asarray(img.convert('RGB')).astype(int)
    return (a[:, :, 0] > 150) & ((a[:, :, 0] - a[:, :, 2]) > 40)


def numeral_mask(img):
    band = np.zeros((img.size[1], img.size[0]), bool)
    y0, y1, x0, x1 = BAND
    band[y0:y1, x0:x1] = True
    return gold(img) & band


def _normalise(mask, h=NORM_H):
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return None
    sub = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    w = max(1, round(sub.shape[1] * h / sub.shape[0]))
    im = Image.fromarray((sub * 255).astype('uint8')).resize((w, h), Image.LANCZOS)
    return np.asarray(im) > 127


def _iou(a, b):
    h = max(a.shape[0], b.shape[0])
    w = max(a.shape[1], b.shape[1])

    def pad(m):
        out = np.zeros((h, w), bool)
        y = (h - m.shape[0]) // 2
        x = (w - m.shape[1]) // 2
        out[y:y + m.shape[0], x:x + m.shape[1]] = m
        return out

    a2, b2 = pad(a), pad(b)
    return (a2 & b2).sum() / (a2 | b2).sum()


def read(path):
    """(text, confidence) for the number printed on the card, or (None, 0.0) if nothing is drawn."""
    img = Image.open(path)
    mask = numeral_mask(img)
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return None, 0.0
    sub = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cols = sub.any(axis=0)
    groups = []
    start = None
    for i, c in enumerate(cols):
        if c and start is None:
            start = i
        if not c and start is not None:
            groups.append((start, i))
            start = None
    if start is not None:
        groups.append((start, len(cols)))
    groups = [g for g in groups if g[1] - g[0] >= 3]
    if not groups:
        return None, 0.0
    digits = []
    conf = []
    for s, e in groups:
        n = _normalise(sub[:, s:e])
        if n is None:
            return None, 0.0
        scored = sorted(((_iou(n, t), d) for d, t in _templates().items()), reverse=True)
        digits.append(str(scored[0][1]))
        conf.append(scored[0][0])
    return ''.join(digits), min(conf)
