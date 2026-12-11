# Known page issues — found, not yet fixed

Kept in the repository so these survive the person who noticed them.
Each entry: what it is, where, why it is not fixed yet, and what a fix would touch.

## 1. Khufu, first stats block: three badge spans sitting loose in the grid

- **Where:** `kings/019-khwfw/index.html`, the first `<div class="stats">` block near the top of the article.
- **What:** three bare `<span class="unv">(لم يُتحقق منه)</span>` elements are direct children of the
  grid container rather than sitting inside a `<div class="stat">` cell. Because the container is a
  CSS grid, they become grid items of their own: three extra cells holding nothing but a badge, in a
  block whose other cells are label/value pairs. On a wide screen they read as three empty boxes.
- **Why not fixed with the 2026-12-11 repair:** the repair closed an unclosed cell in the *second*
  stats block on the same page (`build/check_pages.py` guards that class of defect). These spans are a
  different problem: the markup is balanced, the intent is unclear, and deciding whether the badges
  belong on a neighbouring cell, on the whole block, or nowhere is an editorial call, not a tag fix.
- **What a fix would touch:** one block of `kings/019-khwfw/index.html` only. Khufu's page is
  hand-authored — there is no `data/kings/019-*.json` and the generator never emits `<div class="stats">` —
  so nothing regenerates it and the edit is safe but not repeatable from data.

## 2. Khufu hero art is a placeholder

- **Where:** `kings/019-khwfw/index.html`, the hero figure.
- **What:** the hero is an illustrative/generated image, not a photograph of an object, while the
  owner's standing rule is that every image is a real photograph of the actual thing.
- **Why not fixed:** the image is supplied by the imagery side, not by this build; the aside on the
  page already says imagery is a placeholder until the art arrives.
- **What a fix would touch:** the hero image file and its `plates/cover.jpg` slot only.

## 3. The hero `h1` asks for weight 800; the Arabic face tops out at 700

- **Where:** `index.html`, the `h1` rule (`font-weight:800`), painted by `assets/fonts/noto-naskh-var.woff2`.
- **What:** that file's `wght` axis runs 400 to 700 with a default of 400 (read from its `fvar` table).
  A request for 800 clamps to 700, so the heading renders lighter than the CSS claims. Measured in the
  page at 390: the heading line is 333.47px wide at its default rendering and at a forced `wght` 700,
  and 319.41px at a forced `wght` 400, which is how we know it is painting the top of the axis and not
  something in between.
- **Why not fixed:** rewriting the rule to 700 would make the declaration honest and change nothing
  visually, and getting a real 800 means a different font asset. Neither is a tag fix, and the weight
  the heading should have is an editorial call.
- **What a fix would touch:** the `h1` rule in `index.html`, or the font asset if an 800 is wanted.
