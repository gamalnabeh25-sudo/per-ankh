#!/usr/bin/env python3
"""Render /sites/ from data/sites/index.json.

The page is not rewritten by hand: its own head, nav, footer and JSON-LD stay as they
are, and only the list region is regenerated as the system's card grid (.pa-grid /
.pa-card). The card classes are the system's, not new ones.

    python3 build/render_sites_index.py
"""
import html as H
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = ROOT + "/sites/index.html"
START, END = "<!-- cards:start -->", "<!-- cards:end -->"


def card(s):
    return ('<a class="pa-card" href="%s"><div class="c-body">'
            '<p class="c-m">%s</p><h2 class="c-t">%s</h2><p class="c-d">%s</p>'
            '<p class="c-go">اقرأ التفاصيل ←</p></div></a>'
            % (s["url"], H.escape(s["title_en"]), H.escape(s["title_ar"]), H.escape(s["line_ar"])))


def main():
    idx = json.load(open(ROOT + "/data/sites/index.json", encoding="utf-8"))
    grid = ('<div class="pa-grid">\n' + START + "\n"
            + "\n".join(card(s) for s in idx["sites"]) + "\n" + END + "\n</div>")
    page = open(PAGE, encoding="utf-8").read()

    # the system file owns .pa-card and comes BEFORE the page's own style block, so the
    # page keeps the look it already had and only the card component is borrowed
    if "/assets/pa-standard.css" not in page:
        page = page.replace("<style", '<link rel="stylesheet" href="/assets/pa-standard.css?v=2"><style', 1)

    # بطاقات الصف الواحد بارتفاع واحد، والوصف سطرين بالظبط. القاعدتين دول مكانهم
    # pa-standard.css، وهنا مؤقت لحد ما يوصلوا فيه.
    if 'id="pa-site-cards"' not in page:
        page = page.replace("</head>", '<style id="pa-site-cards">'
            '.pa-grid{align-items:stretch}'
            '.pa-grid>.pa-card{height:100%}'
            '.pa-card .c-d{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;'
            'overflow:hidden;min-height:calc(2*1.7em)}'
            '.pa-card .c-t{-webkit-line-clamp:1}'
            '</style></head>', 1)

    if START in page:
        a = page.index(START)
        b = page.index(END) + len(END)
        a = page.rindex('<div class="pa-grid">', 0, a)
        b = page.index("</div>", b) + len("</div>")
        page = page[:a] + grid + page[b:]
    else:
        a = page.index('<nav class="links">')
        b = page.index("</nav>", a) + len("</nav>")
        page = page[:a] + grid + page[b:]

    open(PAGE, "w", encoding="utf-8").write(page)
    print("sites/index.html: %d bytes | %d cards" % (len(page), len(idx["sites"])))


if __name__ == "__main__":
    main()
