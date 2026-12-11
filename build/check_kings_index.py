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
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'data', 'kings', 'index.json')
KINGS = os.path.join(ROOT, 'kings')


REDIRECT = 'http-equiv="refresh"'
DYNASTIES = os.path.join(ROOT, 'dynasties')
DYNASTY_INDEX = os.path.join(DYNASTIES, 'index.html')
BADGE_CLAIM = 'من قائمة الملوك'
HOMEPAGE = os.path.join(ROOT, 'index.html')
UNCERTAIN_MARKERS = ('غير محسوم', 'تحفظ')
LABEL2PAGE = {
    'الأسرة الأولى': '01-alasrh-alawla', 'الأسرة الثانية': '02-alasrh-althanyh',
    'الأسرة الثالثة': '03-alasrh-althalthh', 'الأسرة الرابعة': '04-alasrh-alraabh',
    'الأسرة الخامسة': '05-alasrh-alkhamsh', 'الأسرة السادسة': '06-alasrh-alsadsh',
    'الأسرة الحادية عشرة': '11-alasrh-alhadyh-ashrh',
    'الأسرة الثانية عشرة': '12-alasrh-althanyh-ashrh',
    'الأسرة الثالثة عشرة': '13-alasrh-althalthh-ashrh',
    'الأسرة السادسة عشرة': '16-alasrh-alsadsh-ashrh',
    'الأسرة السابعة عشرة': '17-alasrh-alsabgh-ashrh',
    'الأسرة الثامنة عشرة': '18-alasrh-althamn-ashrh',
    'الأسرة التاسعة عشرة': '19-alasrh-altasgh-ashrh',
    'الأسرة العشرون': '20-alasrh-alashrun',
    'الأسرة الحادية والعشرون': '21-alasrh-alhadyh-walashrun',
    'الأسرة الثانية والعشرون': '22-alasrh-althanyh-walashrun',
    'الأسرة الثالثة والعشرون': '23-alasrh-althalthh-walashrun',
    'الأسرة الخامسة والعشرون': '25-alasrh-alkhamsh-walashrun',
    'الأسرة السادسة والعشرون': '26-alasrh-alsadsh-walashrun',
    'الأسرة الثامنة والعشرون': '28-alasrh-althamn-walashrun',
    'الأسرة التاسعة والعشرون': '29-alasrh-altasgh-walashrun',
    'الأسرة الثلاثون': '30-alasrh-althalathun',
}


def is_uncertain(entry):
    return any(m in (entry.get('dynasty') or '') for m in UNCERTAIN_MARKERS)


def kings_panel(path):
    if not os.path.isfile(path):
        return None
    with open(path, encoding='utf-8') as fh:
        html = fh.read()
    m = re.search(r'<section class="panel" id="kings">.*?</section>', html, re.S)
    return m.group(0) if m else None


def panel_slugs(block):
    return {u.rstrip('/').split('/')[-1]
            for u in re.findall(r'href="(/kings/[^"]+)"', block)}


def check_dynasty_pages(entries, problems):
    want = {}
    for e in entries:
        if is_uncertain(e) or e.get('alias_of'):
            continue
        page = LABEL2PAGE.get(e['dynasty'])
        if page:
            want.setdefault(page, set()).add(e['slug'])

    for page, slugs in sorted(want.items()):
        block = kings_panel(os.path.join(DYNASTIES, page, 'index.html'))
        if block is None:
            problems.append('dynasty page has no kings panel: dynasties/%s/' % page)
            continue
        if BADGE_CLAIM in block:
            problems.append('dynasty panel still claims the list as its source: '
                            'dynasties/%s/' % page)
        have = panel_slugs(block)
        for slug in sorted(have - slugs):
            problems.append('dynasty page lists a king the list does not give it: '
                            'dynasties/%s/ -> %s' % (page, slug))
        for slug in sorted(slugs - have):
            problems.append('dynasty page is missing a king: dynasties/%s/ -> %s'
                            % (page, slug))

    unsettled = {e['slug'] for e in entries if is_uncertain(e)}
    if os.path.isfile(DYNASTY_INDEX):
        with open(DYNASTY_INDEX, encoding='utf-8') as fh:
            html = fh.read()
        m = re.search(r'<section class="panel" id="unsettled">.*?</section>', html, re.S)
        if m:
            have = panel_slugs(m.group(0))
            for slug in sorted(have - unsettled):
                problems.append('unsettled block lists a settled king: %s' % slug)
            for slug in sorted(unsettled - have):
                problems.append('unsettled block is missing a king: %s' % slug)
        elif unsettled:
            problems.append('dynasty index has no unsettled block for %d king(s)'
                            % len(unsettled))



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


def homepage_kings(problems):
    """The king array embedded in the home page, which drives its count."""
    if not os.path.isfile(HOMEPAGE):
        return None
    with open(HOMEPAGE, encoding='utf-8') as fh:
        html = fh.read()
    i = html.find('DATA=')
    if i < 0:
        problems.append('home page has no DATA block, so its king count cannot be derived')
        return None
    try:
        data, _ = json.JSONDecoder().raw_decode(html[i + 5:])
    except ValueError:
        problems.append('home page DATA block is not valid JSON')
        return None
    return data.get('kings')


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

    aliases = {slug: entry['alias_of'] for slug, entry in slugs.items()
               if entry.get('alias_of')}

    orders = {}
    for slug, entry in slugs.items():
        if slug in aliases:
            continue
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
    check_dynasty_pages(entries, problems)

    real = [e for e in entries if not e.get('alias_of')]
    notes = []
    hp = homepage_kings(problems)
    if hp is not None:
        if len(hp) != len(real):
            problems.append('home page king count is %d, the list has %d kings'
                            % (len(hp), len(real)))
        def base(name):
            # a display-name variant in brackets is the same king; anything
            # else is a different king
            return re.sub(r'\s*\([^)]*\)\s*', ' ', name or '').strip()

        hp_names = {k.get('name', '') for k in hp}
        idx_names = {e.get('name', '') for e in real}
        hp_base = {base(n): n for n in hp_names}
        idx_base = {base(n): n for n in idx_names}
        for key in sorted(set(hp_base) - set(idx_base)):
            problems.append('home page has a king the list does not: %s' % hp_base[key])
        for key in sorted(set(idx_base) - set(hp_base)):
            problems.append('the list has a king the home page does not: %s' % idx_base[key])
        # A king's own page carries the full name with the prenomen in
        # brackets; a list of a hundred and fifty names uses the short form,
        # because the brackets repeat on every line and stop being
        # information. The difference is deliberate: do not "fix" it.
        notes = ['name differs only in brackets, on purpose: home page «%s», list «%s»'
                 % (hp_base[k], idx_base[k])
                 for k in sorted(set(hp_base) & set(idx_base)) if hp_base[k] != idx_base[k]]

    for slug in sorted(set(slugs) - pages - redirects):
        problems.append('index entry with no page: kings/%s/' % slug)
    for slug in sorted(set(slugs) & redirects):
        target = aliases.get(slug)
        if not target:
            problems.append('index entry points at a redirect stub and does not '
                            'say what it is an alias of: kings/%s/' % slug)
        elif target not in slugs:
            problems.append('alias entry points at a king that is not in the list: '
                            '%s -> %s' % (slug, target))

    if problems:
        for p in problems:
            print('FAIL  ' + p)
        print('%d problem(s): %d pages, %d index entries'
              % (len(problems), len(pages), len(slugs)))
        return 1

    if not quiet:
        extra = ''
        if aliases:
            extra += ' (%d alias entry: %s)' % (
                len(aliases), ', '.join('%s -> %s' % kv for kv in sorted(aliases.items())))
        for note in notes:
            print('NOTE  ' + note)
        print('OK  %d directories (%d pages, %d redirect stub), %d index entries, '
              'same slugs both ways, %d unique order keys%s'
              % (len(pages) + len(redirects), len(pages), len(redirects),
                 len(slugs), len(orders), extra))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
