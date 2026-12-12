# Traps hit on Beni Hasan, and what each one taught

Written for whoever takes this over. Each entry is the trap, how it surfaced, what resolved it, and the rule it left behind. The tomb is not the lesson; these are.

## 1. The drawing and the page were two different drawings

**What happened.** `bh15-plan.svg` carried the length label at x 575; the shipped `bh-15-baqet-iii.html` carried the same label at x 560. Both looked right in a screenshot.

**Why.** The page is generated from the record, the record names the SVG file, and the renderer inlines that file at render time. The SVG had been edited after the last render, so the page held a stale copy of a file that still existed in a newer state. Nothing errored: both artefacts were valid, they were just not the same artefact.

**Resolution.** Re-rendered the page from the record after the edit, then checked that the SVG source appears verbatim inside the HTML. Hashes taken of both.

**Rule.** After any edit to a plan SVG, re-render the page and verify the SVG appears byte for byte inside it. Never ship a page and an SVG that were not produced in the same pass.

## 2. The calibration file and the printed dimensions disagreed

**What happened.** The caption printed «نحو 14.9 × 19.8 م»; the calibration file said «نحو 14.8 × 19.7 م». The caption also said the error was "about half a foot in each", while the calibration gave ±0.5 ft on the width and ±0.7 ft on the length.

**Why.** The metre pair had been truncated rather than rounded when it was copied between files, and one tolerance had been written once and applied to two dimensions.

**Resolution.** 48.8 ft is 14.87 m and 64.8 ft is 19.75 m, so the rounded pair is 14.9 by 19.8 and the caption was right. The calibration was corrected. The caption now prints each dimension with its own tolerance, in words, with no ± symbol anywhere (bidi can reorder it).

**Rule.** One number lives in one place. Any figure printed on a page is traceable to a line in the calibration file, and the two are compared before shipping. Every dimension carries its own tolerance.

## 3. The shrine was drawn sealed while the prose described its doorway

**What happened.** The page said the shrine's entrance was cut in the eastern wall of the hall. The plan drew the shrine as a closed box outside the right-hand wall with no opening at all. A reader would have seen a sealed room.

**Why.** Two separate faults. The prose sentence attributed to Newberry something he does not say — his text has only that a small shrine is "excavated" in the south-eastern corner. And the drawing had omitted the doorway that the plate does draw: two short jambs and a stub of door leaf, at 4x on a fresh 400 dpi render.

**Resolution.** The doorway is drawn. The prose now says the shrine sits in the south-eastern corner, that the plate draws its doorway in the south wall, and that the text does not describe it.

**Rule.** Where the plate draws something the text does not mention, the page says the drawing is the only witness. Where the text says something the plate does not draw, the page says that too. Neither source is allowed to borrow the other's authority.

## 4. The orientation could not hold three ways at once

**What happened.** The plate put east at the top, the text put the shrine in the south-eastern corner, and the entrance sat in the west wall — which reads as the back of a tomb that is cut facing the river.

**Why.** The premise was wrong, not the drawing. Beni Hasan's hill is, in Newberry's own words, "a link in the long chain of cliffs which bound the eastern edge of the Nile valley". The cliff face looks west, so a tomb cut into it opens west. Entrance west, shrine east into the hill, top of the plate east: all three hold.

**Resolution.** The orientation paragraph now carries the reason and the quote. The feature table no longer uses compass words at all; it uses top, bottom, left and right of the plan, and the compass reading is stated once.

**Rule.** When compass words and page geometry disagree, go to the source's own words about where the site sits before choosing which to bend. And never let a table mix compass words with page directions in the same row.

## 5. The scale bar coordinates had no stated provenance

**What happened.** The calibration gave pixel coordinates for the Plate II bar and chamber, but no surviving file was that render, so the numbers could not be re-derived.

**Resolution.** The exact render command is now at the head of the calibration file: `pdftoppm -f 105 -l 105 -r 400 -gray -png bh2.pdf P2-400-105.png`, giving 4455 x 5359 px. Every coordinate is in that render and nowhere else.

**Rule.** A measurement without its render command is not reproducible. Record the command, the resolution and the resulting pixel dimensions.

## 6. A stale paragraph survived in the calibration file

**What happened.** An early note described "a cross wall near the north end carrying an arched doorway and a round feature, and the entrance at the south". All of it was wrong: there is no cross wall, the round features are the two column bases, and the entrance is at the bottom.

**Resolution.** Struck, not quietly corrected, so a successor cannot inherit it by skimming.

**Rule.** Delete wrong notes visibly. A file that keeps a corrected error in place will be read as containing it.

## 7. A dimension label lay across its own dimension line

**What happened.** The length label was written with `text-anchor="start"` inside a group carrying `direction="rtl"`. Measured in the browser at the shipping width, it spanned 424.4 to 575.4 in user units, crossing both the chamber wall at 487.9 and its own dimension line at 545. No screenshot review caught it.

**Resolution.** Every label uses `text-anchor="middle"` and is placed by its centre. The dimension line and the label moved into the right margin and were re-measured.

**Rule.** Measure label boxes in the browser against the lines they must not cross. Do not eyeball them.

## 8. Reading lines from a resized preview

**What happened.** An early pass on Plate IX put the east wall at x 2185 and the top at y 630 by reading a downscaled grid render. The lines are at 2300 and 601.

**Rule.** Read every line from the full-resolution image. A preview is for finding the region, never for measuring it.

## 9. A disagreement was printed that existed only in my own misquote

**What happened.** Two separate claims about tomb 17 were wrong, both inherited from an early note and both carried into the calibration file as if they were readings: that the plate draws six column bases while Newberry describes two columns with antae, and that Newberry calls the chamber "nearly square". Neither holds. His words on p. 54 are that the eastern end "is crossed by two rows of three quatrefoil columns of the lotus-bud type, two of which are still intact" — six, agreeing with the plate — and that "In plan the main chamber is rectangular". The "nearly square" phrase belongs to other tombs in the volume.

**Why it survived.** A disagreement is the most confident-looking thing a page can print. It reads as diligence: two sources weighed, both given. Nobody re-opens a sentence that says the sources disagree, because the sentence itself looks like the re-opening. And the wrong phrase then drove a whole line of reasoning — the square test — that was testing the wrong tomb.

**Resolution.** Both struck with their reasons in the calibration, and the page now prints the agreement. Tomb 17's 1 : 1.37 is rectangular and always was.

**Rule, as a check to run.** Before any sentence that says two sources disagree:
1. Write both quotations out, from the sources themselves, with the page each came from.
2. Read each one against the claim the sentence needs it to make. If either does not literally say it, there is no disagreement, and the sentence must go.
3. If a phrase is doing work anywhere in the work — a test, a filter, a rejection, a dating — open the page it comes from. A phrase remembered from a note is not a quotation, and a phrase remembered from another tomb is not a quotation either.
4. When the disagreement survives all three, print both and choose neither.


## The four findings on tomb 15, and where each one landed

Main sent four findings after reviewing the first tomb 15 set. A successor will meet all four again, so here is what happened to each.

1. **The SVG and the shipped page were different drawings** (dimension label at x 575 in the file, x 560 in the page). Real. Cause: the SVG was edited after the page was last rendered. Fixed by making the page read the SVG at render time and verifying the source appears verbatim inside the HTML; hashes are taken of both. If you edit a plan SVG, re-render before shipping.

2. **The caption's tolerances and metres disagreed with the calibration file.** Real. The caption was right (48.8 ft is 14.87 m, so 14.9 by 19.8) and the calibration was truncating. Fixed both, and each dimension now prints with its own tolerance, in words, no ± symbol.

3. **The shrine was drawn as a sealed box while the prose described its doorway.** Real, and the fault was in the drawing, not only the prose. The plate does draw the doorway: two short jambs and a stub of door leaf at the junction of the shrine and the hall, visible at 4x on a 400 dpi render. The drawing was redrawn with the gap, and the prose was rewritten: the shrine is in the south-eastern corner, its doorway is in the south wall, and Newberry's text does not describe that doorway, so the page says the plate is the only witness. **A successor who redraws a shrine or a side chamber from a plan must go back to the plate and look for the opening before drawing a closed box.**

4. **The orientation could not hold three ways at once** (east at top, shrine in the south-eastern corner, entrance in the west wall). Not a contradiction, and the premise was the error: the hill at Beni Hasan "bound[s] the eastern edge of the Nile valley" in Newberry's words, so the cliff face looks west and a tomb cut into it opens west. Entrance west, shrine east into the hill, top of the plate east all hold. Recorded with the quotation. **A successor must not reason from where the river is; read where the site sits in the source's own words, then assign the compass.**

The general lesson from all four: the page, the drawing and the evidence file are three artefacts that drift apart silently. Check them against each other, not against a screenshot.

## Giza private tombs: the starting point

**Source settled.** Flentye, Laurel, "The Mastabas of Ankh-haf (G7510) and Akhethetep and Meretites (G7650) in the Eastern Cemetery at Giza: A Reassessment", in Hawass and Richards (eds), *The Archaeology and Art of Ancient Egypt: Essays in Honor of David B. O'Connor*, vol. I, Cairo 2007, pp. 291-308. Full text, with a text layer, at `https://gizapyramids.org/static/pdf%20library/flentye_fs_oconnor.pdf`. It can be quoted directly.

**Already read.** That article, for G 7650: the mastaba's core and southern extension, the chapel with its two false doors, the entrance embrasure, the east wall's viewing scene with the Relief of Meretites (MFA 37.2620, 105 by 68.5 cm), the west wall's slaughtering scenes, and the north wall reconstructed with an offering bearer leading an ibex. Also the Digital Giza record pages for G 7650 (site 1269, individual 529): eight shafts A B C V W X Y Z, 255 catalogued finds with expedition numbers, and the published and unpublished document lists.

**Not read.** Porter and Moss III. Both available renderings return only their beginnings to a fetch: the gizamedia PDF gives 2.8 KB of front matter, the archive.org text stops inside Abu Rawish. Giza's entries begin far later. The route that will work is page-level extraction — the PDF pulled down whole and read page by page, or the archive's page images — not another fetch of the same URL. Until that is done, no Giza page may cite P&M at first hand.

**The first three tombs I would open**, in this order:
1. **Ankh-haf, G 7510.** The same Flentye article covers it beside G 7650, so its walls are readable at no extra source cost, and it is the neighbour G 7650's page already compares itself to.
2. **Ankhmare.** A named entry in the P&M tranche, so a decorated chapel is likely, and it is not covered by Flentye, which makes it the test of whether the method works on a tomb read from P&M alone.
3. **Bebib.** Also a named entry, and a different cemetery position, which tests whether the page shape survives a tomb whose publication is a single monograph rather than an article.

The inventory of what P&M lists is in `giza/giza-inventory.md`, with the 259 entries captured so far and the note that the volume claims 1590.

## The renderer here is the copy that produced the shipped G 7510 page

`render_tomb.py` in this folder is the giza agent's copy of 10:26 on 2026-12-13. Two behaviours in it matter when a page is rebuilt:

- It does not render the `image_slots` gallery, so a record carrying twelve wanted photographs does not print twelve empty boxes. The list stays in the record because it is the wanted-photo list.
- It linkifies a bracket number only when that number is a real source in the record, so a quotation's own entry number cannot become a footnote link. That fault put two dead anchors on the G 7837 page and was fixed here rather than on the page.

Rebuilding a page from this pair reproduces it byte for byte, checked on G 7510 at 10:26: renderer output 17,649 characters against the delivered page 17,649. The only additions made after rendering are the two head lines the renderer does not emit, `meta name="description"` and `rel="canonical"`, so a regeneration must add them back before the page ships.
