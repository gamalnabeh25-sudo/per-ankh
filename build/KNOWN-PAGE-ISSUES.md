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

## 3. «الإلهي / الإلهية» is not a breach of the gods-naming rule — decided, do not re-open

- **Where:** 19 occurrences in 7 pages of the live tree (`beliefs/*/index.html`, `library/index.html`,
  `index.html`), all in our own voice, none inside a quotation.
- **What:** the owner's rule is about what we call the gods: «المعبودات», never «الآلهة», and never
  «الإله» as a name for one. `إلهي` / `إلهية` is the adjective — «ولادة إلهية» describes a birth,
  «المحكمة الإلهية» describes a court, «الطفل الإلهي» describes a child. None of them names a god.
- **Decision, 2026-12-11:** the adjective stays. Rewriting it would make the Arabic worse to satisfy
  a rule that was never about it. If the owner ever rules otherwise it is a one-line change per page,
  but nobody asks him about an adjective.
- **Audit that produced this, so it is not re-run from scratch:** in the live tree the noun forms
  appear 18 times in 8 files — «الإله» 16 times, all inside «…» quotations, and «الآلهة» twice inside
  the book title «الآلهة الكونية وفكرة الخلق». «فرعون», «الفرعون» and «للإله» appear nowhere on the
  live site. The breach is in the new king prose: 16 new `data/kings/*.json` files on
  `content/kings-data`, 94 occurrences, 86 of them in our own voice, sitting in `sections[n].narration`
  and `sections[n].paragraphs[m].text`, which `build/render_king.py` reads. They must be corrected
  before those king pages are rendered; no rendered page carries them today.

## 4. Museum photographs that cannot go on the homepage cards as they stand

Twelve graded photographs exist for the museum grid. Six can ship. Six cannot, for two
reasons, and the reasons are in the image manifest `data/museum-images.json`, which records
the Commons title, author and licence for every file.

**Wrong object on the card (3).** Each is a real photograph of a real object, just not the
object the card is about:

| card | card says | the photograph is | manifest entry |
| --- | --- | --- | --- |
| `mentu2` | تمثال الملك منتوحتب الثاني | `Seated Figure of Nefer-hotep`, Walters Art Museum 22214 | `mentu2.webp` |
| `amen3` | تمثال الملك أمنمحات الثالث الجالس | `Middle Kingdom Statue, Cairo Museum` — a generic Middle Kingdom statue, not this king | `amen3.webp` |
| `tanis` | أبو الهول التانيسي للملك أمنمحات (JE 1520-13, Cairo) | `Great Sphinx of Tanis, Paris` — the Louvre's sphinx | `tanis.webp` |

What unblocks them: a photograph of the actual object, from the Egyptian Museum where the
object is, not from a search for the object's name.

**Licence needs visible attribution the homepage cannot give (3).** All three are CC BY-SA
4.0, which requires the author named where the image is shown. The homepage rule is that no
caption or credit ever appears under an image, so they cannot ship until a credits block
exists on that section.

| card | file | author | licence |
| --- | --- | --- | --- |
| `rosetta` | `rosetta.webp` | Awikimate | CC BY-SA 4.0 |
| `sen1` | `sen1.webp` | tobeytravels | CC BY-SA 4.0 |
| `geese` | `geese.webp` | Djehouty | CC BY-SA 4.0 |

What unblocks them: the credits block, not another image search.

**Can ship (6):** `narmer` (public domain), `psmask` (public domain), `funerary`, `relief`,
`architecture`, `pscoffin` (all CC0). One check on `pscoffin`: the card is about the lid of
the silver sarcophagus and the photograph is titled `Silver Sarcophagus of Psusennes I`; same
object, worth a look before it ships.

The arithmetic, so nobody has to re-derive it: twelve files, six ship, three wrong object,
three licensing. The publisher's count of nine left over does not match this list, and three
of the twelve are unaccounted for if it is nine.
