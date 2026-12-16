# Narration filters — what is apparatus, what is content

A clip is recorded from a page's section text. Some of what sits in a section is apparatus a
listener cannot use: catalogue numbers, Latin book titles, citation brackets, the editor's notes
about what he could not check. `build/gen_spoken.py` strips that, and this file records the
borderline calls, because the same sentence will come back in the next batch and a filter decided
in conversation is a filter lost.

The test is not "is this short" or "is this filler". It is: **would a listener be worse off
without it, and is the page going to keep it?** Anything the page is going to remove is not worth
recording at all, and anything that is honest disclosure stays even when it reads like padding.

## Kept: «ملاحظة الترجمة» — «بترجمة عن الإنجليزية: …»

- **Decision:** not a filter. It stays in the narration and is recorded as written.
- **Why:** naming who translated a passage is disclosure, not padding. Cutting it would make a
  translated sentence sound as if it were the site's own reading of the source.
- **Also decided the same way:** `087/s1`, earlier the same day.

## Filtered: «جملة الوعد عن الموقع» — «وسنضيف ما يتوفر…»

- **Decision:** filtered out. No clip is recorded for a section whose text is this promise.
- **Why:** it belongs to the third bucket, the 87 disclosure sentences, and it is going to be
  removed from the page. Recording it would put a promise into an audio file that the page no
  longer makes, and the clip would outlive the sentence it reads.

## The queue, as the audio side reports it (not re-measured here)

- 95 stable pages → **45 filtered out** (every section already has a file), **50 remaining**.
- Of those 50, **19 pass every filter**, so 19 are ready to record.
- **The largest single blocker is a sentence on the 210-sentence list**: 44 pages are held by
  content, not by audio. So the 63 confirmed sentence defects, plus the four new ones, unblock
  a large part of the audio queue at once. That is the argument for doing the sentence work
  before anything else after the windows.
- **Open, not smoothed over:** 19 + 44 = 63, which is more than the 50 remaining pages. Either
  the 44 includes pages that also pass every filter, or one of the three numbers is counting a
  different unit. Ask before quoting any of them together.
