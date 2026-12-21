# Incidents

What went wrong, how it surfaced, what fixed it, and the rule it left behind. Each
entry is written for whoever runs the next window.

## 2026-12-15: the disk cleanup deleted the repository

**What happened.** The workspace disk reached 94% of its cap, so the build agent
deleted a set of stale directories under `/tmp`, including `/tmp/freshclone`. That
directory was not a spare copy. It was the git repository behind every worktree in
`/tmp`: the worktrees carried only a `gitdir:` pointer into it. Deleting it removed
the object database, and with it every commit that existed only on that machine:

- the candidate commit prepared for the midnight window,
- the branch that re-cut the atlas,
- the branch that gave every baseline line an owner and a date.

Pushed history was unaffected: `origin/main` was on the remote, and the 78 remote
branches were intact.

**How it surfaced.** The next `git` command in a worktree failed with
`fatal: not a git repository: /tmp/freshclone/.git/worktrees/...`. Until that
command ran, the tree looked healthy: files present, gates passing, nothing to
suggest the history underneath was gone.

**What fixed it.** The working trees had survived, so the content had survived. The
repository was cloned again from the remote, and the candidate tree was rebuilt from
the surviving worktree. The rebuild was proved, not assumed:

- `git diff --stat` against `origin/main`: 23 files, +275/-132, the same numbers the
  lost commit had.
- `build/publish.sh`: exit 0, `GATES PASS`.
- the atlas patch applied to the rebuilt tree failed at `index.html:1480` and nowhere
  else, exactly as it had on the lost commit, and applied cleanly on `origin/main`.

The rebuilt commit has a different hash from the lost one. The content is identical;
the hash cannot be, because a commit is its parents and its time as well as its tree.

**Rules.**

1. Before any `rm -rf` under `/tmp`, run `git worktree list --porcelain`. A path that
   appears there, and the repository its worktrees point into, are not deletable.
2. The working clone lives outside `/tmp`, where nothing cleans it automatically.
3. A commit that exists only on one machine is one `rm` away from not existing. Push
   it, or export it, before it matters.
4. When a tree has to be rebuilt, prove it with numbers against the remote, not with
   a memory of what it contained.

## 2026-12-16: "CSS is 63% of the page" was the homepage's JPEG share

**What happened.** The CSS-extraction batch was scheduled for the next morning on the strength of
one sentence: CSS is 63% of a page's weight, so pulling it out of every page is the lever. The
number was repeated for half a day of planning, and it was measuring something else. **63% is the
JPEG share of the homepage**, not the CSS share of anything.

The real split, as measured for the 17 Dec window:

- `001-narmr`: 1,055,454 bytes total · **webp 882,382 (84%)** · woff2 142,716 (14%) ·
  **css 10,665 (1%)**.
- homepage: 5,555,113 bytes total · **jpg 3,348,092 (63%)** · webp 1,621,398 (31%) ·
  **css 24,285 (0.4%)**.
- the CSS is inline, and inline CSS is a real share of the HTML file: on the homepage the
  `<style>` blocks are **196,063 raw bytes of a 1,247,840-byte file (15.7%)**, which is about the
  24,285 the table above counts once compressed. So extraction saves ~196 KB raw and ~24 KB
  compressed per page. A real saving. **Not the lever. The images are the lever.**

**How it surfaced.** The measurements above were taken while checking the claim instead of
repeating it, one day before the batch would have started.

**What changed.** The 17 Dec 09:00 CSS extraction was cancelled and replaced with the weight-budget
bundle (`perf/budget`) in the 00:00 window. The CSS work returns on the day the image work ends.

**Rules.**

- **A percentage is quoted with its numerator and its denominator**, or it is not quoted. "63%"
  alone survived a whole planning cycle because nobody asked "63% of what".
- **Compressed and raw bytes are different units** and do not sit in the same table without a
  column that says which is which. The css line above is compressed; the webp and jpg lines are
  not, because images do not gzip.
- **One visual change and one structural change never ship in the same week.** When a page looks
  wrong afterwards, the cause has to be findable, and two batches in one week is how it stops
  being.

## 2026-12-20: the page-vs-data comparison sees a third of the references

**What happened.** `check_page_vs_data` was asked to compare every reference on a king page with
the data the page is built from. It compares 237 references. The data holds 686. The other 449
are not compared at all, and the gate prints a clean line either way.

**Why.** The gate pairs a page's `<li id="rN">` with the data's numeric id. 57 king pages name
their list items something else (`1a`, `r_sel`, `r_koula`), and 39 pages have no references
section in the HTML at all. Measured on `31983cd8`: 154 pages with data, 237 of 686 references
reachable, 35%.

**What it means.** "A rebuild from data cannot lose a word" is true for the 237 references the
gate can see, and unproven for the rest. A page whose references are not compared can lose a
sentence in a rebuild and no gate will say so.

**Rules.**

- **No rebuild of a king page from its data while that page's references are not all compared.**
  Not a warning: a rebuild writes over the page, and the page is the only copy of anything the
  data does not hold. This rule stands until the id naming is unified and the gate reports
  `0 unreachable`.
- **A coverage number belongs next to any "0 differences" number.** "0 where the page says more"
  over 35% of the references is a different claim from the same sentence over 100%.
- **`check_data_wider` fails on the direction a rebuild cannot undo**: where the page's citation
  continues past the data's, the data is missing words the page carries, and the next render
  deletes them. Measured 0 on `31983cd8` after the five citations were moved into the data.

## 2026-12-21: a gate that always says «not applicable» is furniture

**What happened.** Three gates were found in one day printing a number without seeing the thing
they name. `check_contrast` counted a CSS background instead of a painted pixel, so 205 findings
on the homepage were 2. `check_text_loss` compared a page with itself. `check_page_vs_data` sees
237 of 686 references. In each case the line was green or near-green, and the number was real
arithmetic about the wrong object.

**Why.** Each gate had a fallback for the case it could not measure, and the fallback printed
something that reads like a result. `check_rebuild` compared the tree against `HEAD` while
`publish.sh` commits before it pushes, so at gate time `git diff HEAD` is empty: it printed
«no page changed against HEAD» and exited 0 on a tree it was supposed to guard. Measured on
`0b33052f`, 21 Dec 2026: the old code compared 0 pages, the new one compares 15.

**What fixed it.** The base became `build/base_commit.txt`, the sha `publish.sh` writes down
itself; a missing base fails instead of passing; and a STALE sanction returns 1 instead of
printing and passing.

**Rules.**

- **A gate that always prints «not applicable» is furniture.** If a guard cannot apply in the
  path it runs in, it belongs in front of the thing that acts, not beside it: the render guard
  lives in `stage-render.sh`, in front of the writer, and `publish.sh` proves instead that
  nothing was rewritten.
- **Every guard is broken on purpose before it is believed.** A gate that returns 0 on its own
  break is a report, not a gate. Measured 21 Dec: `pa-sec-body` doubled printed FAIL and exited 1
  with the wrapper strip disabled, and ok with it in place.
- **Tag balance is not evidence that the markup is right.** A body wrapped twice balances
  perfectly. Count the thing per section and compare with the page's own count.

## 2026-12-21: the renderer deleted every quiz, and the log said «rendered»

**What happened.** `render_king.py` rebuilt `<article>` from the page's sections and its own
template. The quiz block — `<!--quiz:start-->…<!--quiz:end-->`, a `<section id="quiz">` plus a
JSON script — lives inside that `<article>`, so every render removed it: 12 words of visible text
and 14–17 questions on each of the 24 king pages that carry a quiz, 363 questions in total. The
renderer printed `rendered …` and exited 0, so nothing in the log said a page had lost anything.
Found on 21 Dec by comparing every word of 001, 002 and 030 before and after a render.

**Why.** The replaced region was chosen by the `<article>` element rather than by the sections
inside it, so everything else the article held went with it. Nothing counted the quiz, and the
paragraph-count gate could not see it: the quiz is not a paragraph.

**What fixed it.** The renderer keeps the page's quiz block and appends it after the credits.
`build/check_render_text.py` parses `#quiz-data` before and after and fails when the question
count drops, naming the page.

**Rules.**

- **Replacing a region deletes everything in it that the replacement does not know about.** The
  unit of replacement is the section, not the element that happens to contain the sections.
- **A block built by another script is still the page's text.** It survives a render like any
  paragraph, and a gate counts it by name, not by «the page still looks complete».

## 2026-12-21: a commit removed a section from fifteen pages and did not name one of them

**What happened.** `15534bf5` («ship: content chain, audio clips, Amarna tombs, reference links») took
the «ما لا نعرفه» section off fifteen king pages: 027 s4 · 055 s9 · 063 s9 · 066 s9 · 083 s4 ·
093 s4 · 094 s4 · 095 s4 · 096 s4 · 097 s4 · 098 s5 · 099 s5 · 111 s4 · 113 s4 · 119 s4. Its
message names none of them. The pages went live without the section for a day, and the audio
recorded for those sections stayed behind as eleven orphan clips.

**Why.** The commit was a batch ship. Its message lists the removals it meant (020 · 037 · 049 s98 ·
052 · the dynasty headings), and those were duplicates whose twin stayed on the page. These fifteen
were not: the data still carried the section, the page did not, and nothing compared the two. A
paragraph count on the page cannot see a whole section leave it.

**What fixed it.** The blocks were restored verbatim from `git show 33e98f18:<page>`, not rebuilt
from the data, and the section count on each page was compared with the count before the removal:
5→5, 9→9, 4→4 on all fifteen. Nine of the fifteen brought their player back with them, which
re-wired nine of the eleven orphan clips.

**Rules.**

- **A commit that removes a section names it by id and title in the message.** The rule existed
  before this commit; this is what it looks like when it is skipped: fifteen pages, one line of
  message, no name.
- **A removal is proved by comparing the page with its data, not by reading the diff.** The diff
  was reviewed and passed; the data still had the section, and nobody asked it.
- **Restore from the commit, never from the data.** The data carries the words; the page carries
  the block. Rebuilding from the data reopens every difference between the two, and the section
  comes back in a shape the owner never approved.

## The duplicate listen button and the file that was never missing (21 Dec)

Two defects the owner saw on his own phone, in one page, and neither was a content mistake:

- **Two generators, one button each.** `inject_player.py` and `render_king.py` write a listen button with `data-title` and no icon; `open_player.py` writes one with an icon and no `data-title` — and it never looked at what the page already had. On `kings/001-narmr` ten sections got both, so 25 buttons stood for 15 keys, and one press started the same clip twice. Every gate we had measured content and structure, so none of them could see a button that was simply there twice. `build/check_listen_buttons.py` is the count: buttons must equal distinct `data-s` keys, and every button must carry a `<span>` for its label.
- **`play().catch()` accused a file that plays.** The player sets `preload="none"`, so the first press starts the fetch, and `play()` rejects for reasons that say nothing about the file — blocked playback, media not ready yet. The catch printed «تعذر تحميل الملف الصوتي» for all of them. `tl-1.mp3` returns 200, `audio/mpeg`, 13.16 s. The catch now waits for `canplay` and retries once, then says «اضغط تشغيل تاني»; the failure line appears only when `au.error` is set. `build/check_player_promise.py` enforces both halves.
- **An avatar that failed left an empty square.** The chip's `onerror` removed the image but kept `.has-av` (7px padding, `line-height:0`), so a broken avatar painted a small empty box beside the menu. It now clears the class and puts the gold «حسابي» back.
