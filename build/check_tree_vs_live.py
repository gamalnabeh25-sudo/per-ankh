#!/usr/bin/env python3
"""Every page in this tree has to answer on the live site, and so does every clip it offers.

All the other gates read the tree. None of them fetches the site, so a page that exists here
and answers 404 there passes every gate we have. This one asks the site itself:

  * every `index.html` in the tree -> the URL a visitor would type;
  * every clip the page's player map promises -> `<page>/audio/<key>-<part>.mp3`.

It is not in `publish.sh`: before the deploy a new page cannot be live yet, so the gate would
fail on every page it is supposed to welcome. It runs after the deploy, on the live site.

  python3 build/check_tree_vs_live.py
  python3 build/check_tree_vs_live.py --base https://example.test --limit 20
  python3 build/check_tree_vs_live.py --only audio

It also runs the other direction, on the tree alone: a clip on disk that no slot on its own
page claims is a file nobody can reach. That is how 19 pages shipped audio with no player at
all — the sound was there, the page had no way to offer it.

  python3 build/check_tree_vs_live.py --only orphans
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_audio_slots as cas  # the same slot reader the audio guard uses

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_BASE = 'https://per-ankh-egypt.vercel.app'
SKIP_DIRS = {'.git', 'node_modules', 'build', 'data', 'assets', 'tools'}
TIMEOUT = 25


def pages(root=ROOT):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith('.')]
        if 'index.html' in filenames:
            out.append(os.path.join(dirpath, 'index.html'))
    return sorted(out)


def is_stub(path):
    """A page that sends the reader elsewhere is not a page of its own: 142-amnmsw is 074."""
    html = open(path, encoding="utf-8", errors="replace").read()
    return "noindex" in html and "rel=\"canonical\"" in html and "index.html" in html.split("rel=\"canonical\"")[1][:200]


def url_for(path, base):
    rel = os.path.relpath(os.path.dirname(path), ROOT).replace(os.sep, '/')
    if rel == '.':
        return base + '/'
    return base + '/' + rel + '/'


def clips_for(path):
    """The player map the page ships: var S={"s1": ["title", 2], ...} -> s1-1, s1-2."""
    html = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'var S=(\{.*?\}),\$=', html, re.S)
    if not m:
        return []
    try:
        table = json.loads(m.group(1))
    except ValueError:
        return []
    out = []
    base = os.path.dirname(path)
    for key, val in table.items():
        parts = 1
        if isinstance(val, list) and len(val) > 1 and isinstance(val[1], int):
            parts = val[1]
        for n in range(1, parts + 1):
            out.append(os.path.join(base, 'audio', '%s-%d.mp3' % (key, n)))
    return out


def orphan_clips():
    """Clips on disk that the page's own player map never claims."""
    out = {}
    for page in pages():
        audir = os.path.join(os.path.dirname(page), 'audio')
        if not os.path.isdir(audir):
            continue
        files = sorted(f for f in os.listdir(audir) if f.endswith('.mp3'))
        if not files:
            continue
        html = open(page, encoding='utf-8', errors='replace').read()
        slots = cas.slots_of(html)
        bad = []
        for f in files:
            key, _, part = f[:-4].rpartition('-')
            want = slots.get(key, (None, 0))[1]
            if key not in slots or int(part or 0) > want:
                bad.append(f)
        if bad:
            out[os.path.relpath(os.path.dirname(page), ROOT)] = bad
    return out


def load_known(path):
    known = {}
    if not os.path.exists(path):
        return known
    for line in open(path, encoding='utf-8'):
        if line.startswith('#') or '|' not in line:
            continue
        page, rest = line.split('|', 1)
        files = ''
        for part in rest.split('|'):
            if part.strip().startswith('orphan:'):
                files = part.split(':', 1)[1].strip()
        known[page.strip()] = set(x.strip() for x in files.split(',') if x.strip())
    return known


def head(url):
    req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'per-ankh-gate/1'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return 'ERR:%s' % type(e).__name__


def check(items, base, label, limit, workers=16):
    urls = [(it, base + '/' + it.replace(os.sep, '/').lstrip('/')) for it in items]
    bad = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for (it, u), code in zip(urls, ex.map(lambda p: head(p[1]), urls)):
            if code != 200:
                bad.append((it, code))
    print('%s: %d in the tree | %d answer 200 | %d do not'
          % (label, len(items), len(items) - len(bad), len(bad)))
    for it, code in bad[:limit]:
        print('  MISSING %-58s %s' % (it, code))
    if len(bad) > limit:
        print('  ... and %d more' % (len(bad) - limit))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=DEFAULT_BASE)
    ap.add_argument('--only', choices=['pages', 'audio', 'orphans'])
    ap.add_argument('--allow-orphans', default=os.path.join(HERE, 'known_orphan_clips.txt'))
    ap.add_argument('--limit', type=int, default=20)
    a = ap.parse_args()

    all_pages = [p for p in pages() if not is_stub(p)]
    bad_pages = []
    if a.only in (None, 'pages'):
        rels = [os.path.relpath(p, ROOT) for p in all_pages]
        bad_pages = check(rels, a.base, 'tree pages', a.limit)

    bad_clips = []
    if a.only in (None, 'audio'):
        clips = []
        for p in all_pages:
            clips.extend(os.path.relpath(c, ROOT) for c in clips_for(p) if os.path.exists(c))
        clips = sorted(set(clips))
        bad_clips = check(clips, a.base, 'promised clips', a.limit)

    new_orphans = {}
    if a.only in (None, 'orphans'):
        found = orphan_clips()
        known = load_known(a.allow_orphans)
        for page, files in sorted(found.items()):
            extra = [f for f in files if f not in known.get(page, set())]
            if extra:
                new_orphans[page] = extra
        total = sum(len(v) for v in found.values())
        print('orphan clips: %d on disk with no slot on their page | %d page(s) | %d new'
              % (total, len(found), len(new_orphans)))
        for page, files in list(new_orphans.items())[:a.limit]:
            print('  NEW ORPHAN %-52s %s' % (page, ','.join(files[:6])))
        if not found:
            print('  every clip on disk has a slot')

    if bad_pages or bad_clips or new_orphans:
        print('tree-vs-live: FAIL - %d page(s) and %d clip(s) in the tree do not answer on %s; '
              '%d page(s) with a clip no slot claims'
              % (len(bad_pages), len(bad_clips), a.base, len(new_orphans)))
        return 1
    print('tree-vs-live: pass - %d page(s) and every promised clip answer on %s'
          % (len(all_pages), a.base))
    return 0


if __name__ == '__main__':
    sys.exit(main())
