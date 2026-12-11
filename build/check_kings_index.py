#!/usr/bin/env python3
"""Check the king list against the king pages.

data/kings/index.json is the site's king list. Nothing in the build read it
until this check, so it could drift away from kings/ without anything
noticing. This fails when the two disagree, in either direction, and names
every offending slug so the failure says what to do.

    python3 build/check_kings_index.py

Exit 0 when the list and the pages agree. Exit 1 otherwise, one problem per
line. Add --quiet to print only the failures.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'data', 'kings', 'index.json')
KINGS = os.path.join(ROOT, 'kings')


REDIRECT = 'http-equiv="refresh"'


def page_slugs():
    """Every directory under kings/ that holds a real page.

    A directory holding a redirect stub is not a page: it is a 755-byte
    noindex redirect to the king's real page, and it has no business in the
    king list. Those are returned separately so the caller can report them
    without failing on them.
    """
    pages, redirects = set(), set()
    if not os.path.isdir(KINGS):
        return pages, redirects
    for name in sorted(os.listdir(KINGS)):
        index = os.path.join(KINGS, name, 'index.html')
        if not os.path.isfile(index):
            continue
        with open(index, encoding='utf-8', errors='replace') as fh:
            head = fh.read(2048)
        (redirects if REDIRECT in head else pages).add(name)
    return pages, redirects


def load_index():
    with open(INDEX, encoding='utf-8') as fh:
        return json.load(fh)


def main(argv):
    quiet = '--quiet' in argv
    problems = []

    if not os.path.isfile(INDEX):
        print('FAIL  no king list at data/kings/index.json')
        return 1

    entries = load_index()
    if not isinstance(entries, list):
        print('FAIL  data/kings/index.json is not a list')
        return 1

    slugs, numbers = {}, {}
    for i, entry in enumerate(entries):
        slug = (entry.get('slug') or '').strip()
        if not slug:
            problems.append('index entry %d has no slug' % i)
            continue
        if slug in slugs:
            problems.append('duplicate slug in index: %s' % slug)
        slugs[slug] = entry
        num = entry.get('number')
        if isinstance(num, int):
            if num in numbers:
                problems.append('duplicate number %d: %s and %s' % (num, numbers[num], slug))
            numbers[num] = slug
            want = '%03d-' % num
            if not slug.startswith(want):
                problems.append('slug does not carry its number: %s says %d' % (slug, num))

    orders = {}
    for slug, entry in slugs.items():
        order = entry.get('order')
        if not isinstance(order, int):
            problems.append('index entry has no order key: %s' % slug)
            continue
        if order in orders:
            problems.append('duplicate order %d: %s and %s' % (order, orders[order], slug))
        orders[order] = slug

    pages, redirects = page_slugs()

    for slug in sorted(pages - set(slugs)):
        problems.append('page with no index entry: kings/%s/' % slug)
    for slug in sorted(set(slugs) - pages - redirects):
        problems.append('index entry with no page: kings/%s/' % slug)
    for slug in sorted(set(slugs) & redirects):
        problems.append('index entry points at a redirect stub: kings/%s/' % slug)

    if problems:
        for p in problems:
            print('FAIL  ' + p)
        print('%d problem(s): %d pages, %d index entries'
              % (len(problems), len(pages), len(slugs)))
        return 1

    if not quiet:
        print('OK  %d pages, %d index entries, same slugs both ways, %d unique order keys%s'
              % (len(pages), len(slugs), len(orders),
                 '' if not redirects else ' (%d redirect stub(s) skipped)' % len(redirects)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
