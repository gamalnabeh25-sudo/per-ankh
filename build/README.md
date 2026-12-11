# build

Two rules for anything in this directory.

## One writer per page family

`render_king.py` is the only thing that may write a king page. It lives on
`content/kings-data` today and it moves with the data, not with this note. No
hand edit, no one-off script, no other generator writes `kings/*/index.html`.

The reason is written in this repository's own history: `build/build_sites.py`
built the site pages once and was deleted, and the next pages in that family
were built by hand from a stale template, which is how a caption naming a
photograph from the 1870s ended up under three covers that carry photographs
from Wikimedia Commons. A generator that is deleted after it has done its work
is not a generator, it is a one-off script that happens to have produced pages.

So: keep the generator runnable, keep it in the repository, and keep this line
in front of whoever touches the pages next.

## The form is fixed, the content is not

`check_king_render.py` compares a rendered page against the live one as DOM
structure with the text removed. Narmer's live page is the form. A rendered
page may differ in its words and its images and in nothing else.

    python3 build/check_king_render.py 001-narmr /tmp/rendered.html

It fails, naming each one, on a class or id the live page has and the render
dropped, on a class or id the render invents, and on any structural difference
in sequence. Run it before every generator change: the first run against the
renderer as it stood found 105 differences on one page, most of them a second
design system the renderer carried with it.

## The king list

`check_kings_index.py` keeps `data/kings/index.json` honest against the pages,
the dynasty panels, the unsettled block and the home page's king array. It
fails in both directions and names every offending slug.

    python3 build/check_kings_index.py
