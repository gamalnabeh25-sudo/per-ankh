#!/usr/bin/env python3
"""A migration gate: what did the rebuild lose?

check_render_matches_live asks "does the renderer give back the same page?" That is
the right question for a page already generated from data, and the wrong one for a
page being migrated out of a frozen HTML into the data: the migration changes the
page on purpose, and an equality gate answers no to the change it is asking for.

So this asks the other question, in one direction only. Everything the live page
has must still be there:

  images    every file the page loads - <img src>, <source srcset> - must be in the
            rendered page, compared by file, not by description. The ?v= stamp is
            ignored: it is a cache version, not a different picture.
  sections  every section id on the live page must be on the rendered one.
  text      every Arabic word on the live page must be on the rendered one, as a
            multiset: a word that disappears is content that disappeared.

What the data adds is counted and printed, never failed - a migrated page grows
section ids it never had, and a gate that hides the growth hides the page growing a
second copy of something.

    python3 build/check_render_keeps.py                    # every king page
    python3 build/check_render_keeps.py 107-entf-shtb-ka-ra

What it cannot see: it compares what a reader gets, not what the data says. A page
that keeps every image and every word while pointing them at the wrong section is a
pass here.
"""
import collections
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _guard():
    spec = importlib.util.spec_from_file_location(
        'check_render_matches_live', os.path.join(HERE, 'check_render_matches_live.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def image_files(html):
    """Every file the page loads, by path, with the cache stamp removed."""
    files = set()
    for m in re.finditer(r'<img[^>]*\bsrc="([^"]+)"', html):
        files.add(re.sub(r'\?.*$', '', m.group(1)))
    for m in re.finditer(r'<source[^>]*\bsrcset="([^"]+)"', html):
        for part in m.group(1).split(','):
            url = part.strip().split(' ')[0]
            if url:
                files.add(re.sub(r'\?.*$', '', url))
    return {f for f in files if not f.startswith('data:')}


def section_ids(html, slug=''):
    ids = set(re.findall(r'<details[^>]*\bid="([^"]+)"', html)) | set(
        re.findall(r'<section[^>]*\bid="([^"]+)"', html))
    # the page's own root id is a container, not a section: it is the slug, and the
    # renderer has no reason to reproduce a wrapper it replaces
    return {i for i in ids if i != slug}


def words(html):
    body = re.sub(r'<(script|style)\b.*?</\1>', ' ', html, flags=re.S | re.I)
    return collections.Counter(re.findall(r'[\u0621-\u064a]+', body))


def lost(live, rendered):
    """Items present in live and missing from rendered, with the count short."""
    short = {}
    for item, n in live.items():
        have = rendered.get(item, 0)
        if have < n:
            short[item] = n - have
    return short


def check(slug, guard, renderer):
    page = os.path.join(ROOT, 'kings', slug, 'index.html')
    live = open(page, encoding='utf-8').read()
    rendered, err = guard.render_into_temp(renderer, slug)
    if rendered is None:
        return False, 'refused: %s' % err
    problems = []
    live_img, out_img = image_files(live), image_files(rendered)
    missing_img = sorted(live_img - out_img)
    if missing_img:
        problems.append('image(s) gone: %s' % ', '.join(missing_img[:6]))
    live_sec, out_sec = section_ids(live, slug), section_ids(rendered, slug)
    missing_sec = sorted(live_sec - out_sec)
    if missing_sec:
        problems.append('section(s) gone: %s' % ', '.join(missing_sec[:6]))
    short = lost(words(live), words(rendered))
    if short:
        problems.append('word(s) gone: %s' % ', '.join('%s x%d' % (w, n) for w, n in
                                                       sorted(short.items())[:6]))
    added_sec = len(out_sec - live_sec)
    added_words = sum(words(rendered).values()) - sum(words(live).values())
    detail = ('images %d/%d · sections %d/%d · words %d/%d · added sections %d · added words %+d'
              % (len(live_img & out_img), len(live_img), len(live_sec & out_sec), len(live_sec),
                 sum(words(live).values()) - sum(short.values()), sum(words(live).values()),
                 added_sec, added_words))
    return (not problems), detail + ('' if not problems else ' | ' + ' | '.join(problems))


def main(argv):
    guard = _guard()
    renderer = guard.load_renderer()
    slugs = argv or [os.path.basename(os.path.dirname(p))
                     for p in sorted(__import__('glob').glob(os.path.join(ROOT, 'kings', '*', 'index.html')))]
    ok = 0
    bad = []
    for slug in slugs:
        if not os.path.exists(os.path.join(ROOT, 'data', 'kings', slug + '.json')):
            print('N/A  %-40s no data file' % slug)
            continue
        good, detail = check(slug, guard, renderer)
        if good:
            ok += 1
            print('ok   %-40s %s' % (slug, detail))
        else:
            bad.append(slug)
            print('LOST %-40s %s' % (slug, detail))
    print('render keeps: %d page(s) · kept %d · lost %d' % (ok + len(bad), ok, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
