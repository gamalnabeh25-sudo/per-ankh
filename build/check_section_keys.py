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


def stack_sections(page_html, skip):
    """The same set of ids, read with a stack instead of a regular expression.

    `drawn_sections` matches a `<details>` up to the first `</details>`, so a section drawn
    inside another section would be folded into its parent and never counted on its own -
    silently, which is the failure mode this whole file exists to catch. The stack keeps the
    open sections in order, so the inner one closes first and is counted where it belongs.

    Today the two agree on all 155 pages (936 drawn prose sections with the exclusions applied,
    1058 without), and 0 of the 1059 `<details>` elements in the tree are nested. The check runs anyway, because the day one
    is nested is the day the counter above starts under-reporting and nobody would see it.
    """
    out = set()
    body = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', page_html)
    stack = []
    for m in re.finditer(r'<details\b([^>]*)>|</details\s*>|<p\b[^>]*>([\s\S]*?)</p>', body, re.I):
        tag = m.group(0)
        if tag[:8].lower() == '<details':
            mid = re.search(r'\bid="([^"]+)"', m.group(1))
            stack.append([mid.group(1) if mid else None, 0])
        elif tag[:9].lower() == '</details':
            if stack:
                sid, paras = stack.pop()
                if paras and sid and sid not in skip:
                    out.add(sid)
        else:
            text = re.sub(r'<[^>]+>', ' ', m.group(2))
            if stack and len(re.sub(r'\s+', ' ', text).strip()) >= 2:
                stack[-1][1] += 1
    return out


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
    nesting = []
    drawn_total = 0
    for path in pages:
        slug = os.path.basename(os.path.dirname(path))
        html = open(path, encoding='utf-8', errors='replace').read()
        keys = keys_of(html)
        if keys is None:
            no_player += 1
            continue
        drawn = drawn_sections(html, skip)
        drawn_total += len(drawn)
        stacked = stack_sections(html, skip)
        if stacked != set(drawn):
            nesting.append((slug, sorted(set(drawn) - stacked), sorted(stacked - set(drawn))))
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
    print('nesting guard: %d drawn prose section(s), regex and stack agree on %d of %d page(s)'
          % (drawn_total, len(pages) - len(nesting), len(pages)))
    for slug, only_regex, only_stack in nesting:
        print('FAIL %-28s nesting guard: %d section(s) the regex folds into a parent (%s), '
              '%d the stack sees alone (%s)'
              % (slug, len(only_regex), ', '.join(only_regex[:20]) or '-',
                 len(only_stack), ', '.join(only_stack[:20]) or '-'))
    return 1 if (found or nesting) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
