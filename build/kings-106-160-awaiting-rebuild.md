# Kings 106-160 — state note (23 Dec 2026)

This note records the state of the kings 106-160 batch so the next agent does not
have to rediscover it. It is not a page and nothing renders it.

## What is in the tree

- `data/kings/` holds the content data for kings 106-160 (49 files).
- The four pages `127`, `130`, `133`, `139` carry page edits: a neutral `kp-cover`
  wrapper on 130 and 133 (three image files each), and one in-page figure each on
  127 (scarab EA 42204) and 139 (axe-head UC 30079).
- No `<figcaption>` sits under any image on those pages: the sentence above the
  image carries the object, the museum and the number.

## What is not done

- The page text of the 49 pages has not been re-synced to the data. Where a page
  still carries older wording of a paragraph, the page wording was kept on
  purpose: the page is the judge and the paragraph is the same statement.
- The references panel on 44 pages does not match the data: 35 pages use
  `kp-panel`, 9 use an `<ol>` list with `1a`/`2a` labels that the data does not
  have. Rebuilding those panels is its own change with its own dry run.
- `og:image` is absent from every king page (0 of 155). That is a site-wide item
  and not part of this batch.
- The 126/s1 paragraph added in this batch names the Latin spelling
  `Sekhemreshedwaset`, so it has no spoken counterpart: `check_spoken` refuses a
  Latin letter in the audio script, and `build/gen_spoken.py` is not run
  (`build/check_idempotent.py:44`). The `narration` field of 126/s1 is therefore
  left exactly as it was and the `spoken` entry stays as it was, on purpose. The
  page carries one more paragraph than the audio says, and that gap is written
  here rather than left to be rediscovered.

## Rules this batch was built under

- Egyptian sources first; foreign academic sources named as themselves.
- Every opinion under its holder's name.
- No paragraph is deleted to make room for another.
- No shared file is edited from this batch: `kings/index.html`,
  `build/render_king.py`, `build/known_narration_defects.txt`,
  `known_removals.txt` and `KNOWN-PAGE-ISSUES.md` stay untouched.
