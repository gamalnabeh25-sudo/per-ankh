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

# The unit is a drawn <details> with an id that holds at least one <p> with text. No character
# minimum: a two-line section is a section a visitor opens and reads.
EXCLUDED = os.path.join(ROOT, 'build', 'section_key_exclusions.txt')


def exclusions():
    out = []
    for line in open(EXCLUDED, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if line:
            out.append(line)
    return out


def keys_of(page_html):
    m = re.search(r'var\s+S\s*=\s*\{([\s\S]*?)\};', page_html)
    if not m:
        return None
    return set(re.findall(r'"([^"]+)"\s*:', m.group(1)))


def drawn_sections(page_html, skip):
    """id -> paragraph count, for every drawn <details id=...> that holds a <p> with text."""
    out = {}
    body = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', page_html)
    for m in re.finditer(r'<details\b[^>]*\bid="([^"]+)"[^>]*>([\s\S]*?)</details>', body):
        sid, inner = m.group(1), m.group(2)
        if sid in skip:
            continue
        paras = 0
        for pm in re.finditer(r'<p\b[^>]*>([\s\S]*?)</p>', inner):
            text = re.sub(r'<[^>]+>', ' ', pm.group(1))
            if len(re.sub(r'\s+', ' ', text).strip()) >= 2:
                paras += 1
        if paras:
            out[sid] = paras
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

    skip = set(exclusions())
    print('excluded by name: %s' % ', '.join(sorted(skip)))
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
        drawn = drawn_sections(html, skip)
        for sid in sorted(drawn):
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
    print('section_keys: %d page(s) with a player | %d prose section(s) drawn and not in S, on %d page(s)'
          % (len(pages) - no_player, len(found), len(by_page)))
    print('section_keys: %d page(s) with no player at all, a separate item (the component), not a missing key'
          % no_player)
    print('section_keys: %d page(s) will need keys once the player component lands'
          % (len(by_page) + no_player))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
