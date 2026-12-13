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

## Merge note: `build/render_king.py` exists on two branches

- **Where:** `build/render_king.py`, on `fix/digital-lab` (commit 0ef6c3f) and on `feat/renderer-art-legend`.
- **What:** 0ef6c3f changes the citation marker so it sits after the sentence that cites its work
  instead of at the end of the paragraph (`refs_sup` plus the new `para_text`). A paragraph with one
  reference is unchanged and no whitespace moves. `feat/renderer-art-legend` carries its own copy of
  the same file, so it must be rebased on 0ef6c3f before either branch is merged. Merging one over the
  other without a rebase silently drops one of the two changes.
- **Why not fixed here:** the two branches belong to different work streams; rebasing is the owner's
  call, and the note is the cheap way to make sure it is not missed.
- **What a fix would touch:** `build/render_king.py` only.
