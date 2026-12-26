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
  hand-authored and `build/render_king.py` refuses it with `no article block found`, so nothing
  regenerates it and the edit is safe but not repeatable from data. A `data/kings/019-khwfw.json`
  does exist (added in `f80c93c6`) and the schema checks run on it, but the page is not drawn from it.
  An earlier version of this entry said no such data file existed; that was wrong, and a record that
  states the wrong reason is worse than a missing one because it sends the next reader to the wrong place.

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

## Before any king page is rebuilt: compare the sources, not the counts

- **Where:** every page rebuilt from `data/kings/<slug>.json`.
- **What:** the data file can carry more references than the live page and still lose one. On
  2026-12-13 the rebuilt 045 would have carried five references and dropped محمد بيومي مهران, which
  supports two explicit claims on the live page («سنوسرت أكبر أبناء أمنمحات الأول بلا ريب» ص108, and
  «سنوهي عاش في عهد أمنمحات الأول وولده سنوسرت الأول» ص95). A count of references would have passed.
- **The step, before the render:** list the works named in the live page's reference list, list the
  works named in the data file's `references`, and name every work present in the first and absent from
  the second. A page is not rebuilt while one is missing, unless the owner of the content states that
  the claim it supported is gone from the new text. The comparison is on works, not on item counts, and
  not on markers: markers can agree with a list and still leave a claim without its source.
- **Why it is written here and not in a script:** the decision needs a reader who knows what the claim
  was. A script can print the two lists; it cannot decide whether a missing source lost a claim.
- **What a fix would touch:** nothing by itself. It gates `python3 build/render_king.py <slug>`.

## A key nothing reads is not storage, it is a trap

- **Where:** every file under `data/kings/`.
- **What:** six files (045, 146, 147, 148, 149, 150) carried a `narration` key inside each paragraph, 88
  keys in all. `PARA_KEYS` in `build/validate_data.py` does not know the key, every reader takes narration
  at section level, and `build/render_king.py` emits one listen button per section. So those 88 keys were
  read by nothing: dead data inside a schema that rejected them. A schema that accepts a key no reader
  reads is worse than one that refuses it, because the next writer will put text there and expect it to be
  heard.
- **The rule:** a new key is added only after something is shown to read it. Until then it is refused, not
  stored. Narration is now section-level only, and `build/check_narration.py` warns rather than fails: the
  section text is written for the ear, so it is no longer required to match the paragraphs word for word.
- **What a fix would touch:** `build/validate_data.py` if a key is ever genuinely added; nothing otherwise.

## A citation is read from its sentence, not from its page

- **Where:** any block of page-number corrections for a source whose pages carry more than one work.
- **What:** one page of ج4 carries «صالح ص189» and «كتاب الميت ص31» and «حواس ص61». A block built by
  collecting every page number on a page and attributing it to a single source attributes numbers to
  whoever did not say them. The number belongs to the work its own sentence names.
- **The rule:** before a citation block is applied, each line is read from its sentence in the source, not
  from the page it sits on. A line that changes a number without naming the entry it comes from is not
  applied.

## A page built by hand is lost at the first re-render

- **Where:** the king pages. 155 of them in the tree, 135 with a `data/kings/<slug>.json`, 20 with none
  (093–100, 125, 126, 132, 135–138, 142, 157–160).
- **What:** no page in the tree carries the current renderer's mark: zero pages contain `pa-sec`. 120 are
  in the older `details.acc` shape and 35 carry neither. Nothing in the repository ties a page to the data
  file it came from, so no one can say which page a file regenerates. A page rebuilt from a file that is
  thinner than the page loses text silently — that is what nearly happened to 045 and its مهران claims.
- **The rule:** every page that is built records the hash of the data file it came from, in the page or in
  a build log. A page whose origin no one can name is not a documented page.
- **What a fix would touch:** the renderer (write the hash into the page) and a one-off pass to classify
  the 20 pages that have no data file.

## A listen button with no file is a silent 404

- **Where:** `kings/002-hwr-aha/index.html` had three disabled listen buttons whose files
  (`intro-1.mp3`, `s9-1.mp3`, `s10-1.mp3`) are not on the site. The visitor pressed and nothing happened.
- **What was done:** the three buttons were removed, 939 bytes; the files and the rest of the page are
  untouched. A button that plays nothing is a visible defect; its absence is a gap that can be filled.
- **The check that prevents it, one line, to run with every batch:** for every `<audio>` and every
  `data-s` in the tree, does the file it names exist next to the page?

## The check to run with every batch: does every listen button have its file, and is its section a reference list?

- **Where:** every `kings/*/index.html`.
- **What:** a `<button class="lbtn" data-s="X">` plays `audio/X-1.mp3`. Two ways it goes wrong: the file is
  absent (a silent 404), or the section is a reference list, which by standing decision carries no audio.
- **State after the 2026-12-13 pass:** three buttons with no file removed from 002; the `refs` button
  removed from 001, 002 and 019, which were the only three that had one. Zero buttons now point at a
  missing file, and zero pages carry a `refs` button. The `refs-1.mp3` files stay on disk, unlinked.
- **The check, one pass:** for every `data-s` in the tree, does `audio/<data-s>-1.mp3` exist beside the
  page, and is `<data-s>` a reference section?

## نور الدين: two number kinds in one source, and the sentence decides which

- **Where:** every king page that cites عبد الحليم نور الدين.
- **What:** his king lists and his running text are numbered differently. The list page in the
  file is the printed page plus six (file 723 = printed 717, the Eighteenth Dynasty list from
  Ahmose to Ay; file 717 = printed 711, the Eleventh and Twelfth Dynasty list). His body text is
  the printed page plus four. One page can carry both kinds, which is why the defect appeared twice.
- **The rule:** for each number, read the sentence. If it is about an entry in a king list, the
  number is printed and stays. If it is about the running text, the number is a file page and the
  printed page is that number minus four. Never subtract from a number whose kind was not read
  from its sentence, and never subtract twice from a number that was already converted.
- **What a fix would touch:** the pages' citation numbers only.

## Petrie is «بتري» in Arabic, one spelling for the whole site

- **Where:** every page that names the excavator in Arabic.
- **What:** the site carried both «بيتري» (53 times, 14 pages) and «بتري» (36). One man read as
  two names. The Arabic source the site cites writes «بتري» and never «بيتري».
- **The rule:** «بتري» everywhere; the Latin form stays only inside a reference's own title.
- **What a fix would touch:** page text only.

## A spelling check belongs before the recording, not after

Whoever writes the text checks its spelling. Whoever records a clip reports a
bad word and does not fix it. If the narrator fixes the clip and nobody fixes
the page, the site then holds two different texts and shows neither as the
wrong one.

Picture strips and reference lists carry no listen button either: captions and
citations are not read aloud, so a play button there plays noise.

## kings/019-khwfw — unbalanced `</div>`

The page carries 196 `<div>` openings and 197 closings: one `</div>` has no
partner. It was measured on the committed file, so it predates the reference
work of 13 December 2026 and is not caused by it. It is recorded here rather
than fixed there because the page is under active work by another task; a stray
closing tag usually renders without a visible symptom, which is what makes it
worth writing down instead of leaving to be noticed.

## Which king pages the generator cannot rebuild — the one list

Counted on `137ec21f` with the 2026-12-14 window patches applied. Every number was counted from the tree at the moment of writing.

- **`kings/` holds 155 directories. 154 of them are king pages; 1 is a redirect page** (`142-amnmsw`, a `<meta http-equiv="refresh">` to `/kings/074-amnmsh/` with eight words of visible text). A folder in `kings/` is not automatically a king page.
- **119 of the 154** carry the article block `build/render_king.py` rewrites (`<article class="pa-article"` or `<article>`). **35** do not.
- **119 of 154 build today = 77.3%.** After the «؟» data patch, all 119 build.
- **The failure is safe:** a page in the 35 is not written and the code returns 1. Nothing is half-rendered.

### The 35 are two different problems — do not merge them into one number

- **34 pages on the `kp-` template.** The generator finds no article block because the whole template has no generator, not because some pages of it are odd. They are maintained by direct edit: a link, a citation or a badge on them does not come from `data/`. All 34 have a `data/kings/<slug>.json`; the file is simply not what draws the page.
- **`019-khwfw` — the only page on the generator's own `pa-` template that refuses to build.** Its article is hand-authored and shaped differently from what the renderer expects, so it is the one outlier inside the template that otherwise works.

### Redirect pages in `kings/`

- **`142-amnmsw`** is not a king page: it redirects to `/kings/074-amnmsh/` and exists so an old address still lands. It has no `data/kings/` file and needs none. **It is the only such page in `kings/` today.** It must not be counted in the king-page total, and a future scan that counts directories will count it as one.

### Not in this list

- **017-hwny, 064-akhnatwn, 066-twt-ankh-amwn** have an article block and are rebuildable. They stopped because a paragraph cited a reference the data did not define (the «؟» placeholders). That is a data problem, fixed by `data-question-mark-base-137ec21f`, not a template problem. They were never among the 35.

### What a fix touches

- Any fix in these pages is a **direct edit to the HTML**, plus the same value in `data/` where the field exists — otherwise a later regeneration brings the old state back.
- **`check_rebuild.py` protects them weakly:** its `bnr` and `details` counters are 0 in the `kp-` template, so it can pass a page that lost content. It was built for the `pa-` pages and should not be read as covering these.

### The list

- `088-taklwt-althany`
- `107-entf-shtb-ka-ra`
- `108-st-mrybra`
- `109-amnmhat-alkhams`
- `110-amny-qmaw`
- `112-eywfny`
- `114-swadg-ka-ra`
- `115-ngm-eb-ra`
- `116-amnmhat-ra-nyswnb`
- `121-snkhn-ra-swadgtw`
- `122-mr-skhm-ra-end`
- `123-swahn-ra-snb-myw`
- `124-nfr-htb-althalth-eykhrnwfrt-skhm-ra-snkh-tawy`
- `125-swsr-en-ra-byby-ankh`
- `126-skhm-ra-shd-wast`
- `127-mr-khbrw-ra`
- `129-snkht-en-ra-thwt-aa`
- `130-antf-alkhams`
- `131-antf-alsads`
- `132-antf-alsaba`
- `133-swbk-em-saf-alawl`
- `134-swbk-em-saf-althany`
- `135-dghwty`
- `136-mntwhtb-alsads`
- `139-smn-ra`
- `141-entf-althamn-skhm-ra-hr-hr-maat`
- `146-awsrkwn-althalth`
- `147-taklwt-althalth`
- `148-eywbwt-althany`
- `156-nfrytys-alawl`
- `157-mwts`
- `158-bsamwtys`
- `159-hgr-awkwrys`
- `160-nfrytys-althany`
- `019-khwfw` — `pa-` template, the one outlier

## `gen_spoken.py` does not reproduce 44 stored spoken lines in 17 pages

- **What:** run today, the generator produces different `spoken` text for 44 sections that already
  exist in `data/narration/spoken/`, spread over 17 pages (`002-hwr-aha`, `013-kha-skhmwy`,
  `019-khwfw`, `034-mrn-ra-alawl`, `039-entf-althany`, `042-mntwhtb-althalth`, `046-amnmhat-althany`,
  `052-swbk-htb-alraba`, `065-smnkh-ka-ra`, `066-twt-ankh-amwn`, `077-st-nkht`, `085-bswsns-alawl`,
  `087-awsrkwn-althany`, `102-swbk-htb-althalth-…`, `103-nfr-htb-alawl-kha-skhm-ra`,
  `123-swahn-ra-snb-myw`, `127-mr-khbrw-ra`, `156-nfrytys-alawl`, `157-mwts`). Regenerating all of
  them would rewrite the audio script of pages no one asked to change.
- **Why it is not fixed yet:** either those files were written by hand, or the generator changed after
  they were made. Deciding which is right needs the history of each line, not a bulk rewrite. The
  2026-12-14 batch therefore took only the 22 new sections `073-syty-althany` needed and kept every
  existing `spoken` string byte for byte: `+22` entries, `-0` lines.
- **What a fix would touch:** the generator and the stored files together. Until then, a full
  regeneration must never be committed wholesale.
## 172 sections exist in the data and not on the page (40 pages)

- **Where:** the king pages listed below. A count is the number of sections in `data/kings/<slug>.json` that the page does not render; `voices` is excluded because it is not a numbered section on any page.
- **What:** the data is ahead of the page. This is the normal state between writing a section and rebuilding its page, not a defect in either file. The danger is that a card regenerated from the page's own markup freezes the older section list, and a rebuild then leaves the card behind.
- **Why not fixed:** each page needs `build/render_king.py`, and `KNOWN-PAGE-ISSUES` requires the reference lists to be compared before any rebuild. That is 40 rebuilds with 40 comparisons, not a batch job.
- **What a fix would touch:** one page per rebuild, plus its banners: a rebuilt page with more sections needs cards that do not exist yet.

| page | sections in data, not on the page |
|---|---|
| `073-syty-althany` | 22 |
| `077-st-nkht` | 13 |
| `075-sabtah` | 11 |
| `086-shwshnq-alawl` | 11 |
| `062-thtms-alraba` | 9 |
| `046-amnmhat-althany` | 6 |
| `049-amnmhat-althalth` | 6 |
| `076-tawsrt` | 6 |
| `039-entf-althany` | 5 |
| `045-snwsrt-alawl` | 5 |
| `047-snwsrt-althany` | 5 |
| `048-snwsrt-althalth` | 5 |
| `057-thtms-alawl` | 5 |
| `084-smnds` | 5 |
| `042-mntwhtb-althalth` | 4 |
| `050-amnmhat-alraba` | 4 |
| `058-thtms-althany` | 4 |
| `061-amnhtb-althany` | 4 |
| `040-entf-althalth` | 3 |
| `051-swbk-nfrw` | 3 |
| `056-amnhtb-alawl` | 3 |
| `067-ay` | 3 |
| `090-shbaka` | 3 |
| `149-bsmatyk-althalth` | 3 |
| `150-amyrtayws` | 3 |
| `044-amnmhat-alawl` | 2 |
| `078-rmsys-althalth` | 2 |
| `087-awsrkwn-althany` | 2 |
| `091-thrqa` | 2 |
| `092-tnwt-amwn` | 2 |
| `096-wah-eb-ra-abrys` | 2 |
| `014-zwsr` | 1 |
| `037-qa-ka-ra-eby` | 1 |
| `041-mntwhtb-althany` | 1 |
| `043-mntwhtb-alraba` | 1 |
| `064-akhnatwn` | 1 |
| `085-bswsns-alawl` | 1 |
| `143-rmsys-alsaba` | 1 |
| `144-rmsys-althamn` | 1 |
| `145-rmsys-alaashr` | 1 |

## 2. The printed page number is not the PDF page number, and the difference is not constant

- **Where:** every reference line whose citation ends in «(PDF)», and every citation that names a
  page of an Egyptian scholar's volume. 173 reference lines carry «(PDF)»; 93 of them sit in volumes
  that do print a folio.
- **What:** the PDF page and the number printed on that page differ, by a different amount in
  different volumes and in different parts of the same volume. Measured on the rendered page image,
  never computed:
  - عبد الحليم نور الدين، ج1: PDF 84 prints 82 · PDF 90 prints 88 · PDF 212 prints 208 ·
    PDF 213 prints 209 · PDF 281 prints 277. The difference is 2 in the 80s and 90s, and 4 from
    page 212 up.
  - سليم حسن، ج1 · ج3 · ج5 · ج10: PDF 100 prints 100.
  - عبد العزيز صالح، ج1: PDF 100 prints 86.
  - محمد بيومي مهران: PDF 100 prints 99.
  - سليم حسن، ج9 (PDF 97 and 98) and ج11 (PDF 100): no folio printed at all, so PDF numbers are
    the only ones that can be checked.
  - سليم حسن، ج4 (PDF 100 is blank) and ج8 (PDF 100 prints one line, no folio): not measured yet.
- **Why it is not fixed yet:** correcting it is not one command. A citation written with a printed
  number and a reference line labelled «(PDF)» send the reader to a page four or fourteen pages
  away, but the same citation can be right and the label wrong, or the other way round. Each volume
  needs a sample of real citations opened at the number they name before the label is removed for
  the whole volume.
- **What a fix would touch:** the `references[].citation` lines of `data/kings/*.json`, and then
  every citation inside a paragraph that names a page of that volume. The `check_cards.py` and
  citation gates do not look at page numbers, so nothing will fail while this is wrong.
- **Rule.** The number printed on the page is read from the page image, enlarged, one page at a
  time. It is never derived by arithmetic from the PDF page, because the offset is not constant
  within a single volume.

## Release order: responsive images before shared CSS

1. Land the performance batch on its own. Verify the deployed responsive-image changes and report the full production commit SHA before shared CSS work continues.
2. Recut the `system/css-split` patches against that exact deployed commit, including the updated image markup. Do not apply the earlier HTML patches and resolve conflicts page by page. Compare rendered pixels for every affected page type before shipping the new CSS batch.
3. Publish shared CSS in a separate release. Never combine the two batches: either must be reversible without undoing the other. Neither belongs to the December 15 midnight tomb and navigation batch.

## Audio: three different numbers, and which question each one answers

- **Where:** every `.mp3` under `kings/`, `beliefs/`, `dynasties/`, `sites/`, and the `var S`
  map at the top of each page.
- **What:** three counts are in circulation and they are all true, of three different things.
  Measured on `origin/main` (`392babb2`) and identical on `baseline-owner-by`:
  - **249 clips on disk** — `beliefs` 171 · `kings` 54 · `dynasties` 21 · `sites` 3.
  - **249 of 249 return HTTP 200** live at `per-ankh-egypt.vercel.app` (one HEAD request each).
    So the server is not withholding anything; "live returns 222" is not what the server does.
  - **222 clips a page can actually ask for** — `kings` 52 · `beliefs` 170. The player builds
    its URL from `var S`, `{id: [title, parts]}` → `/<slug>/audio/<id>-<n>.mp3`, so a clip that
    no `S` entry names cannot be requested however well it is served.
  - **27 clips on disk that no page can request** — `dynasties` 21 and `sites` 3, both families
    with no player at all, plus `kings/001-narmr/audio/s4-2.mp3`,
    `kings/001-narmr/audio/views-2.mp3` and `beliefs/divinities/audio/refs-1.mp3`. A served file
    nobody can request has no listener, and it is not the same defect as a missing file.
- **Why it matters to the count:** a number without its question is how 56 became 140. Ask
  "on disk", "served", or "reachable from a page" before quoting any of the three.
- **The other direction, not yet a gate:** `var S` on the 120 `kings` pages offers **854 slots**
  with no file, and `beliefs` **19**. Whether a listen button appears for a slot with no file is
  not verified; if one does, it is a button that fails when pressed, which is worse than no
  button. A gate would compare `S` against the files on disk per page and print both directions.

## 087, «تمثاله في جبيل»: «الفرعون» inside a quotation stays as written

- **Where:** `data/kings/087-awsrkwn-althany.json`, section `s5`, in both places the word appears.
- **What:** the word «الفرعون» sits inside a quoted sentence of سليم حسن (ص٢٤٢), not in our own
  prose. The owner's ruling: it stays and is recorded as it is. The rule about naming applies to
  what we write, not to what the source wrote, and rewriting a quotation to suit our style would
  make it no longer a quotation.
- **Not covered by this:** a broken or nested bracket is a page defect wherever it appears, and
  this entry is not a reason to leave one. `build/check_brackets.py` is the gate for that.

## Six section titles carry a count

- **Where:** six sections across the king pages: `086-shwshnq-alawl` s8 «الأقواس التسعة ومتن إدفو», `093-bsmatyk-alawl` s2 «مانيتون وثمانية ملوك», `050-amnmhat-alraba` monument «نقشان على قاعدة واحدة», `129-snkht-en-ra-thwt-aa` s2 «ملكان أم ثلاثة باسم تاعا؟», `018-snfrw` s6 «ثلاثة أو أربعة أهرام؟», `148-eywbwt-althany` s2 «ملك واحد أم اثنان؟».
- **What:** a title that states a number is a claim about the section's content. Add a fourth image and «ثلاث صور» becomes false without anyone editing the title. The count is in the heading and, where the section carries a card, burned into a picture as well.
- **Why not fixed:** three of the six already announce the uncertainty in the title itself («أو»): they do not become false when the evidence moves, they say the number is not settled. The other three are three headings, three cards, a baseline entry and a card regeneration before a publish window, for a defect that has not happened yet.
- **What a fix would touch:** the heading in the page, the title in `data/kings/<slug>.json`, the card for that section, and `build/cards-manifest.json`. Any of the three is a content decision, not a mechanical one.
- **How to notice it:** this entry was found by scanning every section title for a number word or a digit (20 hits in 1293 titles, 14 of them not counts: years, dynasty numbers, measures, a catalogue number, the god Seth, and «واحد» meaning "the same"). A rebuild that changes a section's body should re-read its title against the new body.

## Giza page: eight sections carry no photograph and stay as plain cards

- **Where:** `sites/01-hdbh-algyzh/index.html`, the eight `<details>` numbered ٨، ١٠، ١٢، ١٣، ١٥، ١٦، ١٧، ١٨:
  «مدينة العمال وجبانتها»، «مقبرة عنخ حاف»، «مقبرة دوا-ن-حور»، «مقبرة كا-إم-سخم»، «مقبرة عنخ ماع رع»،
  «مقبرة ورمرو»، «مقبرة رع-خع-اف-عنخ»، «مقبرة ببيب».
- **What:** these eight sections open with a plain card: number, title and the «موثّق» badge, with no
  photograph behind them. Ten other sections on the page carry a real photograph with its licence and
  author recorded in the references section; six more are still being researched.
- **Why not fixed:** the 2026-12-20 imagery pass searched Wikimedia Commons for each of the eight and
  found no free-licence photograph of that specific monument (they are small private tombs and the
  workers' town). A photograph of a different monument under a section is a wrong fact, not coverage,
  and a generated or drawn picture is excluded by the owner's rule, so the section keeps its card and
  its number instead of a picture that is not of it.
- **What a fix would touch:** the section's `<summary>` in `sites/01-hdbh-algyzh/index.html`, a new
  `banners/<section>.webp` set (400/640/720/1000), the crop entry in
  `data/sites/photos-01-hdbh-algyzh.json`, and the licence/author line in the references section.
## One bibliography entry on beliefs/creation is declared exempt from the citation marker rule

- **Where:** `beliefs/creation/index.html`, reference item `r3` (عبد العزيز صالح، «فلسفات نشأة الوجود في مصر القديمة»، مجلة كلية الآداب، جامعة القاهرة، فبراير 1959).
- **What:** the item supports the page but no sentence in the page names that article, so no marker points at it and the reference gate counted it as an orphan. Searched the page for the title and for «فلسفات»: no hit.
- **Decision (owner, 2026-12-20):** keep the entry. An entry that supports the page without an inline marker is normal bibliography practice, and removing it would renumber sixteen following items and every marker that points at them for one line.
- **How the exemption is recorded:** in `build/check_reference_order.py`, the named set `BIBLIOGRAPHY_ONLY` carries the exact page and id with the reason above. The gate skips that pair for the orphan and no-locator rules and nothing else. An exemption written as a named line can be reviewed; a silent one cannot.
- **How it left the baseline:** the baseline line for `orphan r3` disappeared because of this decision, not because the defect was fixed. Recorded here in those words so the next reader does not count it as repair.
- **What would remove the need:** a sentence on the page that cites the article, which would give the entry a marker and let the exemption be deleted.

## 12. Fourteen pages whose text changed under their spoken scripts (2026-12-20)

- **What:** the boilerplate paragraph «المقتطفات التي قرأناها من الكتب الأربعة…» and its second
  sentence were replaced on 16 sections and deleted on 3, and three more pages carried the same two
  sentences and were cleaned. The `narration` and `spoken` files for these pages still hold the old
  text, so a clip recorded from them today would say a sentence the page no longer has.
- **Where:** `kings/042-mntwhtb-althalth` · `045-snwsrt-alawl` · `046-amnmhat-althany` ·
  `047-snwsrt-althany` · `048-snwsrt-althalth` · `049-amnmhat-althalth` · `050-amnmhat-alraba` ·
  `051-swbk-nfrw` · `056-amnhtb-alawl` · `057-thtms-alawl` · `060-thtms-althalth` ·
  `038-entf-alawl` · `039-entf-althany` · `040-entf-althalth`.
- **Audible today:** eleven pages: nothing (no `data-s`). 038: two sections saying deleted
  sentences. 039: one section missing a date. 040: nothing wrong. This line is required in
  every entry from now on: a known issue without its current shape is a note, and notes get
  forgotten.
- **What it costs today:** eleven of the fourteen have no playable audio at all (an `<audio>` element
  and disabled placeholders, no `data-s`), so nothing wrong is audible there. Three are playable:
  038 (5 sections), 039 (9), 040 (6). Of those twenty, `038 s1` and `038 s3` say the deleted
  sentences out loud: a clip that contradicts the page. `039 s8` omits a date range the page now
  carries: a clip that is incomplete, not one that is wrong. The two are not the same defect and are
  not treated the same: 038's two buttons are pulled, 039's stays and is re-recorded with the batch.
- **Why not fixed yet:** regenerating a spoken file needs `build/gen_spoken.py`, which needs the
  Latin-to-Arabic name map. That map lives outside the repository (`/tmp/name_map.json`), so the
  spoken layer cannot be rebuilt by anyone else.
- **What a fix touches:** `build/name_map_harvest.py` derives the map from the repository (Latin in
  the paragraphs, Arabic in the spoken layer, both sides of the same paragraph), commits it at
  `data/narration/name_map.json`, and then `gen_spoken.py` regenerates these fourteen pages. Until
  then no clip is recorded for them: the rule is that a script is compared with the page before it
  is recorded, and these do not pass it.

## 13. Seventeen site pages are an accordion with no player, and three of them have one clip (2026-12-20)

- **What it is:** the build of 2026-12-20 11:16 turned the seventeen `sites/` pages into the
  `details.acc.k1` accordion. None of the seventeen carries a player block, an `<audio>` element
  or a single `data-s`, so the page shape itself could not offer a listen. Measured on the live
  site at 12:32: `sites/09-alkrnk` = 0 `class="lbtn"`, 0 `data-s=`, 0 `<audio>`, 11 `acc k1`.
- **Audible today:** nothing on all seventeen.
- **What was missing was not the styling.** `.pbar`, `.pl`, `.lbtn` and `.pp` are already in each
  site page's own `<style>`. What was missing was a tool that reads this template:
  `build/inject_player.py` only knew the numbered `<span class="num">` headings, so it read these
  pages as having no sections and skipped them. It now reads `id="sN"` with its `<summary>` and
  puts the button at the head of the section body, where the king pages already put theirs.
- **Owner and limit:** the site pages belong to their own owner, routed through main. This entry
  covers the player only; the page text is not touched. Expiry: when the last site page that has a
  clip also has a working player, delete this entry.
- **What has no clip at all:** fourteen of the seventeen. `09-alkrnk`, `10-aldyr-albhry` and
  `13-abw-smbl` have one clip each (s6, s1, s1), and those three now have a player. Wiring cannot
  invent a recording.

## 14. Eight empty «ما لا نعرفه» sections were kept, not deleted (2026-12-21)

- **What it is:** eight king pages carry a «ما لا نعرفه» section whose body names nothing from a
  source: no citation, no page number, no locator. `022` s12 · `023` s7 · `028` s11 · `030` s11 ·
  `034` s7 · `054` s8 · `074` s4 · `106` s4.
- **Why they were kept:** removing one leaves a visible gap in the section numbers (11 · 13), because
  the number is burned into the section's banner image (`banners/bNN.jpg`), and the card generator
  (`gen_cards.py`, named in `build/cards-manifest.json`) is not in the repository, its history, or on
  the machine. A gap on a page we show people is worse than one weak sentence.
- **What is needed before deletion:** either the section numbering is generated at render time so a
  removal renumbers the rest (the number is already printed from position in `build/render_king.py`,
  but the banner is not), or `gen_cards.py` is recovered so the banners can be redrawn.
- **Owner and limit:** content side ready (the eight are identified and their replacement sentences
  are written); deletion waits on renumbering. Delete this entry when the eight are gone and
  `check_cards` passes on the renumbered pages.


## 15. Philae, two sections: the banner search did not reach a specific file (2026-12-23)

- **Where:** `sites/16-fylh/index.html`, sections `s1` and `s3`.
- **What it is:** both sections carry a banner on the `283e9c63` branch whose Commons source was never pinned. The
  branch's own credit line for `s1` names Yasser.mahmoud and links `File:Philae Temple 2022-01.jpg`, which is a land
  view of the pylon and colonnade, not the photograph used as the banner; the best match found for that banner was
  0.777, which is not the same frame. For `s3` the branch names Panegyrics of Granovetter, and none of that
  photographer's twenty Philae files matched the banner (best 0.654); subject searches with Raddato reached 0.676.
- **Why they were not shipped with the other thirteen (2026-12-23):** a banner without a credit line whose file is
  identified is exactly what the site's rule forbids, and a wrong credit is worse than a missing banner. The two
  sections keep an ordinary card, with no image.
- **What this entry does not say:** it does not say Philae has no free photograph. It says **the search did not reach
  a specific file**. Free photographs of Philae are plentiful; what failed is the identification of which file these
  two banners came from. The distinction matters: one is a state of the search, the other is a state of the world.
- **What a fix would need:** either the source of the two branch banners is recovered (the person who made them, or a
  copy with its metadata), or the banners are rebuilt from files chosen and credited from `imageinfo` at build time.
  Until then the two sections stay without a banner and this entry stays open.

## 2026-12-25 — ٣١١ مرجع في داتا الملوك بـ`anchor` فاضي

`data/kings/*.json` فيها ٣١١ مرجع حقل `anchor` بتاعهم `""` (أنماط `1a` و`2a` و`S1`…).
الحقل الفاضي مش عيب في حد ذاته — المرجع مش بيترسم في القائمة بس مش بيتنادى في نص الصفحة.
الفخ: أول ما حد ينادي واحد منهم بـ`href="#2a"` تطلع إحالة ميتة، والباقي `check_reference_order.py`
بيمسكها كـ`dangling` وبتحمر البوابة.

**الواقع المقيس (2026-12-25):** واحد بس منهم بيتنادى — `kings/012-br-eb-sn` المرجع `2a`،
وهو نسخة حرفية من المرجع `1` (نفس المصدر ونفس الرابط). اتظبط `anchor` بتاعه على `r_kper`
و٤ إحالاته بقت تشاور على البند الموجود، فالبوابة بقت `0 blocking`.

**التنضيف الحقيقي (مؤجل بقرار الوالد):** `2a` يتشال من الداتا وعلاماته الأربعة تبقى `[1]`،
عشان رقمين لمرجع واحد بيلبّسوا على القارئ إن فيه مصدرين. يتعمل مع إصلاح اقتران `012`.

## 2026-12-25 — رقعتان اترفضتا على التيب، والإصلاح لسه مش متعمل

- numeral-guard-fix (md5 baab9f7d): patch failed: build/render_king.py:300. المطلوب: المولّد يكتب أرقام عربي-هندي، والجارد يقارن النص ويعدّ الأقسام المرفوضة.
- restore-091-thrqa-v2 (md5 180715ca): patch failed: kings/091-thrqa/index.html:392. المطلوب: فقرة الكرنك/نباتا في 091 + تصحيح ص109←97.

السبب: الرقعتان اتقصّوا على 902255ef النضيف، والشجرة فيها تعديلات 25/12 على render_king.py وصفحة 091.
القاعدة: مفيش --3way ومفيش دمج يدوي. الإصلاح يتعمل من جديد على التيب اللي هيتبني منه، وتتشغّل البوابة اللي كانت هتلمسه.

## 2026-12-26 — stage-contrast بيسيب كروم شغّال، والبوابة بقت مش قادرة تكمّل

`build/check_contrast.py` بيفتح صفحة أو أكتر في كروم بـ`--dump-dom`، ومابيقتلش مجموعة
العمليات بعد الدفعة. النتيجة: العمليات بتتراكم، والذاكرة بتتاكل مع كل تشغيلة.

**المقيس ليلة ٢٥/١٢ (البيئة: ١ جيجا رام، `/dev/shm` ١ جيجا):**
- ١٦٣ عملية `google-chrome` مسرّبة من تشغيلات سابقة، اتقتلوا كلهم، وما اتغيّرش النتيجة.
- صفحة واحدة (`/`): ٢٫٨ ثانية وبتقيس فعلًا (٦ سطور REPORT).
- دفعة ١٢ صفحة: أكتر من ١٠٠ ثانية، صفر سطر لوج، ومفيش `build/out/contrast-progress.json`.
- دفعة ٢٤ و٦٤: نفس الحاجة، صفر سطر.
- الحكم: البوابة مش «حمرا» ولا «خضرا»، هي **مش قادرة تشتغل** على ٣٠٣ صفحة في أمر واحد.

**المطلوب:** `run_batch` يقفل كروم بمجموعة عمليات (`start_new_session=True` + `killpg`)،
ويضيف `--disable-dev-shm-usage`، والدفعة تبقى قابلة للتقسيم مع قراءة
`contrast-progress.json` في أول التشغيل (دلوقتي بيتكتب ومحدش بيقراه، فكل تشغيلة بتبدأ من الصفر).
ولحد ما ده يتصلح، البوابة تتشغّل على مجموعات صفحات صغيرة بنفس البازلاين مقصوص على نفس المجموعة.

## 2026-12-26 — الـsitemap فيه ١٥٥ صفحة ملك، والتقرير بيقول ١٥٤

قياس وكيل تاني على الحيّة: ١٥٥ عنوان تفاصيل ملك في الـsitemap. الرقم المتعارف عليه ١٥٤.
مش معروف الزيادة دي صفحة مكرّرة ولا نسخة قديمة ولا ملك زاد. **مش هتتحقق الليلة** (نافذة نشر)،
ولازم تتحقق قبل ما رقم «١٥٤ ملك» يتقال تاني في أي تقرير.

## 2026-12-26 — /lab/: خانات الجولات البانورامية اتشالت، وجولات ٣٦٠° لسه مطلوبة

قسم «الجولات البانورامية» في `/lab/` كان كله لافتات انتظار: «٤ جولات 360° للمواقع» ·
«الصور البانورامية تُعرض هنا بعد اعتمادها؛ حتى ذلك الحين تظهر الخانة بحالتها الفارغة بدل
صورة مؤقتة» · «الكرنك · صالة الأساطين — الصورة البانورامية قيد الإعداد» · «معبد الأقصر ·
الصرح الأول — قيد الإعداد» · «هضبة الجيزة — قيد الإعداد» · «الصور البانورامية الثلاث غير
معتمدة بعد».

الرقعة `academy-lab-368-v4` (الكوميت `e347da19`، ٢٦/١٢) شالت القسم وحطّت مكانه ٥ أقسام
مرقّمة. الست جمل مسجّلة في `build/known_text_removals.txt`، والرقمين `360` و`6` في
`build/known_number_debt.txt`، والرقم `300` في `academy/index.html` كمان (بنك الأسئلة بقى ٣٦٨).

**واللي اتشال لافتة، مش وعد: جولات ٣٦٠° لكل موقع في الأطلس لسه مطلوبة** — البند
`todo-01M9JEXGH725YPV3K7QA88STK2`. المطلوب: الخانات ترجع لما تبقى فيه جولات معتمدة فعلًا،
مش لافتة انتظار. ولو البند اتقفل من غير ما الجولات تتعمل، الصفحة تبقى نضيفة ومحدش فاكر
إن فيها حاجة ناقصة.

## 2026-12-26 — أربع ملفات بازلاين مفيهماش كود انتهاء: التواريخ فيهم ديكور

`known_content_diff.txt` · `known_page_numbers_defects.txt` · `known_source_name_defects.txt` ·
`known_head_defects.txt` — الأربعة فيهم `by:` مكتوب، ومفيش بوابة بتقرا التاريخ وتفشل لما يعدّي.
يعني التاريخ فيهم ديكور، والديكور أسوأ من مفيش لأنه بيوهم إن فيه حماية.

`check_data_guard` بقى ratchet النهاردة (cap في `build/debt-caps`، مش تاريخ). المطلوب:
الأربعة يتوصلوا بنفس الـcaps، أو يتشال منهم `by:` لو مش مقصود. ومش اتعمل النهاردة لأنه
تغيير في أربع بوابات قبل نافذة نشر.
