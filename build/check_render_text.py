#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Page-level word survival gate for a rendered king page.

Every word the page carried before the render must still be there after it, and
the gate names the section the word went missing from. A render that drops a
paragraph is a page that lost text the owner wrote; counting sections is not
enough, because a section can keep its heading and lose its body.

  python3 build/check_render_text.py <slug> [--before FILE]

Without --before the gate reads the page as committed at HEAD.
Exit code 1 when any word is missing, naming the section.
"""
import io
import json
import os
import re
import subprocess
import sys

WORD = re.compile(r'[0-9\u0621-\u064Aa-zA-Z\u0671-\u06D3]+')


def strip_tags(html):
    html = re.sub(r'<script\b.*?</script>', ' ', html, flags=re.S | re.I)
    html = re.sub(r'<style\b.*?</style>', ' ', html, flags=re.S | re.I)
    html = re.sub(r'<[^>]+>', ' ', html)
    html = html.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    return html


def words(html):
    return WORD.findall(strip_tags(html))


def blocks(html):
    """(id, html) for each top-level <details> block, plus the text outside them."""
    out, outside, i, depth = [], [], 0, 0
    pos = 0
    for m in re.finditer(r'<details\b|</details>', html, re.I):
        if m.group(0).lower().startswith('<details'):
            if depth == 0:
                start = m.start()
                tag_end = html.find('>', m.start())
                mid = re.search(r'id="([^"]*)"', html[m.start():tag_end + 1])
                sid = mid.group(1) if mid else '(no-id)'
                if pos < start:
                    outside.append(html[pos:start])
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                out.append((sid, html[start:m.end()]))
                pos = m.end()
    if pos < len(html):
        outside.append(html[pos:])
    return out, ''.join(outside)


def counts(ws):
    d = {}
    for w in ws:
        d[w] = d.get(w, 0) + 1
    return d


def compare(name, before_html, after_html, problems):
    b = counts(words(before_html))
    a = counts(words(after_html))
    missing = {w: n - a.get(w, 0) for w, n in b.items() if n > a.get(w, 0)}
    if missing:
        total = sum(missing.values())
        sample = sorted(missing.items(), key=lambda kv: -kv[1])[:6]
        problems.append((name, total, sample))
        print('MISSING %-18s %4d word(s): %s' % (name, total, ' '.join('%s×%d' % (w, n) for w, n in sample)))
    return sum(missing.values())


def main():
    slug = sys.argv[1]
    path = os.path.join('kings', slug, 'index.html')
    if '--before' in sys.argv:
        before = io.open(sys.argv[sys.argv.index('--before') + 1], encoding='utf-8').read()
    else:
        before = subprocess.run(['git', 'show', 'HEAD:%s' % path], capture_output=True, text=True).stdout
    if not before:
        print('no before-state for %s (untracked page)' % slug)
        return 2
    after = io.open(path, encoding='utf-8').read()

    bb, b_out = blocks(before)
    ab, a_out = blocks(after)
    amap = {}
    for sid, html in ab:
        amap.setdefault(sid, []).append(html)

    problems = []
    lost = 0
    for sid, html in bb:
        got = amap.get(sid)
        if not got:
            problems.append((sid, -1, []))
            print('MISSING SECTION %-14s the whole section is gone from the page' % sid)
            lost += len(words(html))
            continue
        lost += compare(sid, html, got.pop(0), problems)
    lost += compare('(outside sections)', b_out, a_out, problems)

    # The quiz is a block built by another script and carried inside <article>. A render
    # that replaces the article takes it with it: 363 questions across 24 pages went
    # missing with «rendered» printed and exit 0. Count the questions, not the block.
    def quiz_count(h):
        m = re.search(r'<script[^>]*id="quiz-data"[^>]*>(.*?)</script>', h, re.S)
        if not m:
            return None
        try:
            return len(json.loads(m.group(1)).get('questions') or [])
        except Exception:
            return None

    bq, aq = quiz_count(before), quiz_count(after)
    if bq is not None and (aq is None or aq < bq):
        problems.append(('quiz', -2, []))
        print('MISSING QUIZ %-14s %d question(s) before, %s after' % (slug, bq, aq if aq is not None else 0))
        lost += (bq - (aq or 0))

    if problems:
        print('TEXT LOSS %s: %d word(s) missing across %d place(s)' % (slug, lost, len(problems)))
        return 1
    print('TEXT OK %s: every word of the page survived the render' % slug)
    return 0


if __name__ == '__main__':
    sys.exit(main())
