#!/usr/bin/env python3
"""Connect the four section pages to the main menu.

Gamal (24/12, chatevent-01MAN0BX9Z0000000000000000): «خليهم لهم وصول من القائمة
الرئيسية عادي… شوف مكانهم فين الاساسي وحطه فيهم.»

Before: the four menu entries opened the homepage block (a hash anchor), and the
four section pages (/atlas/ /academy/ /lab/ /civilization-lab/) had no entry from
the homepage at all — the only in-section lines that pointed at them were removed
on 20/12 on his order. After: each entry opens that section's own page.

Scope, three things only:
  * the four anchors inside the main navigation element, on every page that has one;
  * the four CSS rules that attach the menu tile images, which are keyed on the old
    fragment (a[href$="#digital-lab"]::before{...}) - left alone the tiles go blank;
  * the four section cards on the homepage, whose link text is matched exactly
    (افتح المعمل / ابدأ التعلم / ادخل المختبر / افتح الأطلس) and whose href becomes the page.
Nothing else in any page is touched.

    python3 build/patch_nav_four_pages.py           # apply in place, prints a report
    python3 build/patch_nav_four_pages.py --check   # report only, exit 1 if work remains
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# anchor -> (page, link text). Keyed by the old fragment only; the leading "/" of
# subpage navigation is preserved by matching the fragment part.
PAGES = {
    'digital-lab': '/lab/',
    'academy-details': '/academy/',
    'interactive-lab': '/civilization-lab/',
    'atlas-explorer': '/atlas/',
}
# The section card on the homepage carries the same four destinations; its link text
# is what tells the card apart from an in-text mention of the same section.
CARD_TEXT = {
    'digital-lab': ('افتح المعمل', '/lab/'),
    'academy-details': ('ابدأ التعلم', '/academy/'),
    'interactive-lab': ('ادخل المختبر', '/civilization-lab/'),
    'atlas-explorer': ('افتح الأطلس', '/atlas/'),
}
CSS_SELECTOR = re.compile(r'href\$="#(digital-lab|academy-details|interactive-lab|atlas-explorer)"')

NAV_OPEN = re.compile(r'<nav[^>]*(?:id="(?:navlinks|panav)"|aria-label="التنقل الرئيسي في الموقع")[^>]*>')
A = re.compile(r'<a(?P<pre>[^>]*?)href="(?P<href>[^"]*)"(?P<post>[^>]*)>(?P<text>[^<]*)</a>')


def patch_nav(nav_html, page_path):
    """Rewrite the four entries inside one nav element. Returns (html, changed)."""
    changed = 0

    def one(m):
        nonlocal changed
        href = m.group('href')
        frag = href.split('#', 1)[1] if '#' in href else ''
        if frag not in PAGES:
            return m.group(0)
        new_href = PAGES[frag]
        post = m.group('post')
        # A page that is its own destination gets the current-page marker, once.
        if page_path == new_href and 'aria-current' not in post and 'aria-current' not in m.group('pre'):
            post += ' aria-current="page"'
        if new_href != href or 'aria-current="page"' in post:
            changed += 1
        attrs = m.group('pre').rstrip()
        tail = post.strip()
        if tail:
            attrs += ' ' + tail
        return '<a%s href="%s">%s</a>' % (attrs, new_href, m.group('text'))

    return A.sub(one, nav_html), changed


def main(argv):
    check = '--check' in argv
    pages = 0
    entries = 0
    skipped = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in ('.git', 'node_modules', '.vercel')]
        for name in filenames:
            if not name.endswith('.html'):
                continue
            path = os.path.join(dirpath, name)
            rel = '/' + os.path.relpath(dirpath, ROOT).replace(os.sep, '/') + '/'
            if rel == '/./':
                rel = '/'
            with open(path, encoding='utf-8') as fh:
                html = fh.read()
            out = []
            last = 0
            hits = 0
            for m in NAV_OPEN.finditer(html):
                start = m.start()
                end = html.find('</nav>', start)
                if end < 0:
                    continue
                nav, n = patch_nav(html[start:end], rel)
                hits += n
                out.append(html[last:start])
                out.append(nav)
                last = end
            if not out:
                skipped.append(rel)
                continue
            out.append(html[last:])
            new = ''.join(out)
            # The menu tile image is attached by a CSS rule keyed on the old fragment:
            # a[href$="#digital-lab"]::before{background:url(/assets/menu-cards/lab.webp)}.
            # Left alone, the four entries lose their picture and render as blank tiles.
            new, css_hits = CSS_SELECTOR.subn(lambda m: 'href$="%s"' % PAGES[m.group(1)], new)
            hits += css_hits
            if rel == '/':
                for frag, (text, dest) in CARD_TEXT.items():
                    card = '<a href="#%s">%s' % (frag, text)
                    if card in new:
                        new = new.replace(card, '<a href="%s">%s' % (dest, text))
                        hits += 1
            if hits:
                pages += 1
                entries += hits
                if not check:
                    with open(path, 'w', encoding='utf-8') as fh:
                        fh.write(new)
    print('pages with the main menu: %d' % (pages + len(skipped)))
    print('pages changed: %d' % pages)
    print('menu entries rewritten: %d' % entries)
    if skipped:
        print('pages with no main menu (%d): %s' % (len(skipped), ', '.join(sorted(skipped)[:10])))
    if check and pages:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
