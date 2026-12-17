#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Three pages, three answers, and the reason there are three and not two.

shot_page.py decides whether a page was photographed properly. Nothing decided whether
shot_page.py decides properly, so its own rule about `data:,` placeholders went unchecked
for months: a placeholder that is laid out is a hole in the shot, a placeholder with no box
is a page waiting for its own JS to fill it. The difference is a box, and only a test that
draws one can tell the two apart.

  A. <img src="data:,"> WITH a box      -> must be reported, so the tool fails the shot.
  B. <img src="/missing.png"> (404)     -> must be reported as undecoded, so the tool fails.
  C. <img src="data:,"> with NO box,
     inside a closed <dialog>           -> must NOT be reported: this is the shape 137 pages
                                           on this site already carry, and failing it would
                                           make the gate fail everywhere.

B is the one that keeps a future "fix" honest: whoever widens the skip to every `data:` or to
every image that did not load turns B green and breaks the gate's only real job. C is the one
that keeps the gate usable. Neither is optional, which is why this file has three cases.

  python3 build/test_shot_page.py            # exits 0 when all three behave
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shot_page import PROBE, undecoded  # noqa: E402  the probe and the rule the tool itself runs

CHROME = os.environ.get('CHROME', 'google-chrome')

CASES = [
    ('A', 'laid-out data:, placeholder is reported',
     '<body><img src="data:," style="display:block;width:60px;height:60px"></body>',
     'placeholder'),
    ('B', 'a 404 image is reported as broken',
     '<body><img src="missing.png" style="display:block;width:60px;height:60px"></body>',
     'broken-404'),
    ('C', 'a data:, placeholder with no box is skipped',
     '<body><dialog id="lb"><img src="data:,"></dialog></body>',
     'skipped'),
]


def probe(html):
    d = tempfile.mkdtemp()
    path = os.path.join(d, 'fixture.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('<!doctype html><html><head><meta charset="utf-8"></head>' + html + PROBE + '</html>')
    out = subprocess.run([CHROME, '--headless', '--disable-gpu', '--no-sandbox',
                          '--virtual-time-budget=6000', '--dump-dom', 'file://' + path],
                         capture_output=True, text=True).stdout
    m = re.search(r'<div class="sc"[^>]*>(.*?)</div>', out, re.S)
    if not m:
        return None
    return json.loads(m.group(1))


def classify(geo):
    if geo is None:
        return 'no-probe'
    imgs = geo.get('imgs') or []
    if not imgs:
        return 'skipped'
    bad = undecoded(imgs)  # the tool's own function, not a copy of its rule
    if not bad:
        return 'decoded'
    if any(i.get('src', '').startswith('data:, unfilled placeholder') for i in bad):
        return 'placeholder'
    return 'broken-404'


def main():
    failures = 0
    for tag, what, html, want in CASES:
        got = classify(probe(html))
        ok = got == want
        failures += 0 if ok else 1
        print('%s %s  %-46s want %-10s got %s' % ('PASS' if ok else 'FAIL', tag, what, want, got))
    print('%d case(s), %d failed' % (len(CASES), failures))
    print('Three and not two: A is the hole, B keeps a widening of the skip from passing, '
          'C is the shape 137 pages already carry.')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
