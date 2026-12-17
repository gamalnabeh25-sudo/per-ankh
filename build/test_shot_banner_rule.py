#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two banners, two answers: a desert photo passes, one flat sand colour fails.

The rule this tests used to be a flat colour count of 120. It rejected the Sphinx banner on
the Giza page at 390 six times: a real desert photograph came back with 109 distinct colours,
the page was fine, and the tool said no. A threshold that refuses correct work teaches people
to route around the tool, and then it guards nothing where it is needed.

What separates a painted banner from an empty slot is not one number: an unpainted slot has
almost no colours AND no spread. A photo has spread even when it is smooth; a designed card
banner has few colours but real spread. So both signals must agree before the slot is called
empty, and this test holds that line from both sides:

  * the real Sphinx banner (the picture that was wrongly refused) must pass;
  * one flat sand colour with the noise a JPEG leaves must fail.

  python3 build/test_shot_banner_rule.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shot_page import region_stats, unpainted  # noqa: E402

MIN_COLOURS = 24
MIN_STD = 12.0
SPHINX = os.path.join(os.path.dirname(HERE), 'sites', '01-hdbh-algyzh', 'banners', 'sphinx.400.webp')


def flat_sand(path, w=390, h=260):
    from PIL import Image
    im = Image.new('RGB', (w, h), (214, 180, 120))
    px = im.load()
    for y in range(h):
        for x in range(w):
            n = (x + y) % 3 - 1
            px[x, y] = (214 + n, 180 + n, 120 + n)
    im.save(path, 'JPEG', quality=90)
    return path


def stats_of(path, w=390, h=260):
    from PIL import Image
    im = Image.open(path).convert('RGB')
    im = im.resize((w, h))
    tmp = path + '.region.png'
    im.save(tmp)
    st = region_stats(tmp, {'t': 0, 'b': h, 'l': 0, 'w': w})
    os.remove(tmp)
    return st


def main():
    ok = True
    if not os.path.exists(SPHINX):
        print('SKIP: %s is not here' % SPHINX)
        return 2
    st = stats_of(SPHINX)
    verdict = unpainted(st, MIN_COLOURS, MIN_STD)
    print('sphinx banner   stats=%s -> %s' % (st, 'UNPAINTED (wrong)' if verdict else 'painted (right)'))
    ok = ok and not verdict

    sand = flat_sand('/tmp/flat-sand.jpg')
    st2 = stats_of(sand)
    verdict2 = unpainted(st2, MIN_COLOURS, MIN_STD)
    print('flat sand       stats=%s -> %s' % (st2, 'unpainted (right)' if verdict2 else 'PAINTED (wrong)'))
    ok = ok and verdict2
    os.remove(sand)

    print('banner rule:', 'pass' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
