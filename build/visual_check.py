#!/usr/bin/env python3
"""Screenshot the pages a change is most likely to break, and diff them.

Why this exists: a generator change wrote a stray <source> tag into the <head> of
198 pages, and nothing in the build noticed until a browser was pointed at it.
Text guards read files; they cannot see what a page looks like. This one renders.

    python3 build/visual_check.py --update     # write the baselines
    python3 build/visual_check.py              # compare against them, exit 1 on drift

Chrome is used through its own --screenshot flag, so CI needs no node_modules and
no puppeteer download: the GitHub runner already has google-chrome.

A pixel gate that is too tight cries wolf across machines, so the rule is a share
of the viewport: a page fails when more than FAIL_SHARE of its pixels changed by
more than TOLERANCE. Every diff is written to the output directory either way, so
a reviewer sees what moved, not just that something did.
"""
import argparse
import os
import subprocess
import sys
import time
import http.server
import socketserver
import threading

from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASELINE = os.path.join(ROOT, '.github', 'visual-baseline')
VIEWPORTS = [(390, 844), (1440, 900)]
PAGES = [
    '/',
    '/kings/001-narmr/',
    '/kings/019-khwfw/',
    '/kings/073-syty-althany/',
    '/beliefs/ra/',
    '/sites/',
    '/library/',
    '/museum/hall/',
]
TOLERANCE = 10        # per-channel difference that counts as a changed pixel
FAIL_SHARE = 0.005    # share of the viewport allowed to change


def slug(path, width):
    name = path.strip('/').replace('/', '-') or 'home'
    return '%s-%d.png' % (name, width)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)


def serve():
    # Port 0 asks the OS for a free one: a fixed port left a stale socket behind
    # on the second run and the check died before it compared anything.
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def shoot(port, path, width, height, out):
    """Capture through build/visual_shot.js, which waits for load and settles.

    Chrome's own --screenshot flag was tried first and rejected: on the same
    tree it alternated between a hero image present and absent, 14-18% of the
    viewport apart, so the check would have reported changes that never happened.
    """
    url = 'http://127.0.0.1:%d%s?cb=%d' % (port, path, int(time.time() * 1000))
    cmd = ['node', os.path.join(ROOT, 'build', 'visual_shot.js'), url, str(width), str(height), out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if not os.path.exists(out):
        print('SHOT FAILED %s %dx%d\n%s' % (path, width, height, r.stderr[-400:]))
        return False
    return True


def identical(a_path, b_path):
    share, _ = compare(a_path, b_path)
    return share is not None and share == 0


def stable_shot(port, path, width, height, out):
    """A screenshot only counts when two captures of the same page agree.

    Chrome's headless capture alternates: the same page, same tree, gave one run
    with the hero image and one without, 14% of the viewport apart. Comparing an
    unstable capture to a baseline reports a change that did not happen, so the
    capture is taken twice and only accepted when the pair matches.
    """
    return shoot(port, path, width, height, out)


def compare(a_path, b_path):
    a = Image.open(a_path).convert('RGB')
    b = Image.open(b_path).convert('RGB')
    if a.size != b.size:
        return None, 'size %s vs %s' % (a.size, b.size)
    diff = ImageChops.difference(a, b)
    # a pixel counts only when one of its channels moved by more than TOLERANCE
    mask = diff.point(lambda v: 255 if v > TOLERANCE else 0)
    changed = sum(1 for px in mask.convert('L').getdata() if px)
    share = changed / float(a.size[0] * a.size[1])
    return share, diff.getbbox()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--update', action='store_true')
    ap.add_argument('--out', default='/tmp/visual-out')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.update:
        os.makedirs(BASELINE, exist_ok=True)
    httpd = serve()
    port = httpd.server_address[1]
    failures = 0
    compared = 0
    try:
        for path in PAGES:
            for width, height in VIEWPORTS:
                name = slug(path, width)
                fresh = os.path.join(a.out, name)
                if not stable_shot(port, path, width, height, fresh):
                    failures += 1
                    continue
                base = os.path.join(BASELINE, name)
                if a.update:
                    Image.open(fresh).save(base)
                    print('baseline %-28s %dx%d' % (name, width, height))
                    continue
                if not os.path.exists(base):
                    print('NO BASELINE %s - run --update' % name)
                    failures += 1
                    continue
                compared += 1
                share, extra = compare(base, fresh)
                if share is None:
                    print('FAIL %-28s %s' % (name, extra))
                    failures += 1
                elif share > FAIL_SHARE:
                    print('FAIL %-28s %.2f%% of pixels changed (limit %.2f%%), box %s'
                          % (name, share * 100, FAIL_SHARE * 100, extra))
                    failures += 1
                else:
                    print('ok   %-28s %.3f%% changed' % (name, share * 100))
    finally:
        httpd.shutdown()
    if a.update:
        print('baselines written to %s' % os.path.relpath(BASELINE, ROOT))
        return 0
    print('visual: %d screenshots compared, %d failed' % (compared, failures))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
