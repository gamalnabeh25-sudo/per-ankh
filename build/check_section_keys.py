#!/usr/bin/env python3
"""Every prose section drawn on a page must have a key in the player's map.

A section can be written, styled, and shown to a visitor while `var S` never lists it.
Then the text is read but there is no listen button and no slot: anything recorded for it
is buried, and the page promises nothing because it never offered.

So this counts, per page, the prose sections drawn in the markup against the keys in
`var S`. Any section with prose and no key is a failure: the visitor reads it, and it
cannot be heard.

  python3 build/check_section_keys.py
  python3 build/check_section_keys.py --baseline build/known_section_key_defects.txt --strict-baseline
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from baseline_ladder import load, report  # noqa: E402

PROSE_MIN = 200   # characters of visible text before a section counts as prose


def keys_of(page_html):
    m = re.search(r'var\s+S\s*=\s*\{([\s\S]*?)\};', page_html)
    if not m:
        return None
    return set(re.findall(r'"([^"]+)"\s*:', m.group(1)))


def drawn_sections(page_html):
    """id -> visible text length, for every element that carries a section id."""
    out = {}
    body = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', page_html)
    # The prose sections here are <details class="acc pa-sec" id="s6">, not <section>.
    for m in re.finditer(r'<(section|div|article|details)\b[^>]*\bid="([^"]+)"[^>]*>([\s\S]*?)(?=<(?:section|div|article|details)\b[^>]*\bid="|\Z)', body):
        sid, inner = m.group(2), m.group(3)
        if not re.match(r'^(s[0-9a-z-]*|intro|refs)$', sid):
            continue
        text = re.sub(r'<[^>]+>', ' ', inner)
        text = re.sub(r'\s+', ' ', text).strip()
        if len(text) >= PROSE_MIN:
            out[sid] = max(out.get(sid, 0), len(text))
    return out


def main(argv):
    baseline = None
    for a in argv:
        if a.startswith('--baseline='):
            baseline = a.split('=', 1)[1]
    if '--baseline' in argv:
        i = argv.index('--baseline')
        baseline = argv[i + 1] if i + 1 < len(argv) else None
    strict = '--strict-baseline' in argv

    pages = sorted(glob.glob(os.path.join(ROOT, 'kings', '*', 'index.html')))
    found = []
    no_player = 0
    for path in pages:
        slug = os.path.basename(os.path.dirname(path))
        html = open(path, encoding='utf-8', errors='replace').read()
        keys = keys_of(html)
        if keys is None:
            no_player += 1
            continue
        drawn = drawn_sections(html)
        for sid in sorted(drawn):
            if sid == 'refs':
                continue
            if sid not in keys:
                found.append((slug, sid))

    known, expired = load(baseline, strict)
    if baseline:
        return report(known, [0] * len(known), found, expired, 'section_keys', strict, '%s | %s')
    by_page = {}
    for slug, sid in found:
        by_page.setdefault(slug, []).append(sid)
    for slug in sorted(by_page):
        print('FAIL %-28s %2d prose section(s) with no key: %s'
              % (slug, len(by_page[slug]), ', '.join(by_page[slug][:60])))
    print('section_keys: %d page(s) with a player, %d without | %d prose section(s) drawn and '
          'not in S, on %d page(s)' % (len(pages) - no_player, no_player, len(found), len(by_page)))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
