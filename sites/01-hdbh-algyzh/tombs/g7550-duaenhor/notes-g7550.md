# G 7550 Duaenhor — working notes (grounding pass, 2026-12-12 late)

Not a page yet. Sources read first hand this pass are marked (read); everything else is named as
not read.

## Porter and Moss III — entry for G 7550 (read, local pm3.txt lines 16387-16410)

> G 7550. Duaenhor King's son of his body, Companion of his father. Temp. Khufu to Menkaure c.
> Parents, probably Kawa'b (tomb G 7120) and Hetepheres [II] (tombs G 7110, 7350).
> Stone-built mastaba. LG 58.
> **Plan XXIX**
> Plan and sections, Reisner, Giza Necropolis, i, figs. 11, 88.
> Chapel. Plan, id. ib. fig. 118, pp. 208 [27], 309; L. D. Text, i, pp. 83-4, with plan.
> (x) Deceased and family. L. D. ii. 82 [b].
> (2) Table scene. (3) At bottom, butchers (much destroyed). See Reisner, op. cit. p. 328 [4].
> (4) [1st ed. 2] False-door of deceased. Upper part, L. D. ii. 82 [a].

Note the (x): the first place is printed with a cross, not a number, so the entry's own numbering
of the chapel starts there and runs to (4). The places are not assigned to walls anywhere in the
entry.

## Reisner, Giza Necropolis i, p. 208, entry (27) — read off the page image, not OCR

- 'Prince' Duwanebor (the book's spelling; Porter and Moss print Duaenhor).
- Mastaba type VI a; chapel type (3 a), of nummulitic limestone, decorated.
- Two shafts, types 3 amx and 6 b (2) (unfin.).
- Son of Ka-wab and Hetep-heres II (?).
- (a) 4.7 x 1.6 m.; area 7.52 sq. m.; prop. 1/2.94. See Fig. 118.

This matters for the page: Reisner prints the chapel's dimensions in metres, so unlike the
Plan XXXI tombs this one has a scale that comes from the source rather than from a measured
plate. The scale bar on Fig. 118 (0-1-2-3 m.) can be checked against the printed 4.7 x 1.6 m.

## Reisner Fig. 118 — the chapel plan (read; crop at /downloads/giza/g7550-fig118-400.png)

Rendered from the Giza Archives PDF of ch. 7 (pp. 197-212), page image at 400 dpi.
- The figure carries its OWN north arrow, pointing right, and its OWN scale bar, 0 to 3 m.
  So this page's compass is the source's statement for this figure, like G 7510's Flentye Fig. 4,
  not the shared-arrow convention of Plan XXXI. The caption must say which.
- What the figure shows: the mastaba core with the chapel attached, masonry courses drawn as
  blocks, a stair of steps at the bottom right running down, and a dashed rectangle at the top
  left inside the core.
- What it does not show: the decorated walls' scenes. It is a plan, not a wall record.

## Reisner figs. 11 and 88 (plan and sections) — NOT yet read

They are in the same volume. Next pass: find them in maps_drawings.pdf and in the chapter PDFs,
and decide which one the page traces for the sections. Porter and Moss cites them for "plan and
sections", so a section drawing may exist to pair with Fig. 118.

## Digital Giza, site 1176 — https://giza.fas.harvard.edu/sites/1176/full/ (read live)

- Tomb Owner: Duaenhor (G 7550)
- Attested: Hetepheres II (G 7110-7120); Kawab (G 7110-7120); Nebtyhetep (in G 7550)
- Excavators: Lepsius; Reisner
- Lepsius No: L.58 / Lepsius 58 / LG 58
- PorterMoss Date: Khufu to Menkaure; Baer Date: End of Dynasty 4 or later
- Site Type: Stone-built mastaba
- Shafts: G 7550 Chapel a; G 7550 A; G 7550 B; G 7550 X; G 7550 Y; G 7550 Z
- Finds: 137 listed
- Maps and plans: "Plan of G 7550" at https://giza.fas.harvard.edu/mapsandplans/5592/full/ and
  "G 7550, Shaft A" at https://giza.fas.harvard.edu/mapsandplans/35637/full/

## Files kept for the next pass

- /downloads/giza/reisner1/ch_7_pp197to212.pdf — Reisner i, pp. 197-212 (the G 7550 entry)
- /downloads/giza/reisner1/ch_7_pp213to230.pdf — next chapter, in case the notes to the plates sit there
- /downloads/giza/reisner1/maps_drawings.pdf — Reisner i maps and drawings (not yet searched)
- /downloads/giza/reisner1/p209-13.png — page 209 at 400 dpi (Fig. 118 and Fig. 119)
- /downloads/giza/g7550-fig118-400.png — Fig. 118 crop at 400 dpi, for tracing

## Next steps

1. Locate Reisner figs. 11 and 88; decide what the page draws.
2. Measure Fig. 118 by pixel runs at 400 dpi, check the runs against the printed 4.7 x 1.6 m and
   the 0-3 m bar, then trace.
3. Build record.json (owner, places, texts, silences, slots), both plan compositions, render,
   capture at a real 390 and at 1440, count «صورة مطلوبة» and img tags.
4. Also fix G 7760's «مضبوطاً» in the same archive, and say so in the manifest (main's ruling).

## Fig. 118 measured at 400 dpi (crop /downloads/giza/g7550-fig118-400.png, 1497x1190)

Method: binarised at <128, then horizontal and vertical runs of >=100 px printed row by row and
column by column. All coordinates below are pixels in that crop.

Chapel rectangle:
- top edge    row 139-140, x 285 to 1020
- bottom edge row 393-394, x 283 to 854 (a second run at row 396, x 508-854, is the step)
- left wall   col 286, y 134 to 395
- right wall  col 1018-1022, y 139 to 435 (it runs past the bottom edge - the wall continues
  into the masonry below)
So the chapel interior is 735 px wide by 255 px tall.

Scale bar (rows 1038-1051, x 232 to 708): the bar spans 476 px for 0 to 3 m, so 158.7 px per m.

The check, which is the reason this figure is worth tracing:
- 735 px / 158.7 = 4.63 m against Reisner's printed 4.7 m - 1.5% short
- 255 px / 158.7 = 1.61 m against Reisner's printed 1.6 m - 0.4% long
- Reisner's own area agrees with his dimensions: 4.7 x 1.6 = 7.52 sq. m, exactly what he prints.
So the figure's bar, the figure's rectangle and the printed dimensions agree to under 2%, which is
inside the line thickness. The page can therefore state proportions taken from the printed
dimensions and report the bar measurement as a check on the drawing, rather than either refusing
a dimension or inventing one.

Other elements seen in the runs and in the 2x view, to be traced next pass:
- masonry blocks drawn around the chapel on all sides (the mastaba core), as separate courses
- a stair of steps at the bottom right: cols 856-860 and 998-1000 running from y 772 down to 1135
- a dashed rectangle at the top left inside the core (rows ~60-140, cols ~400-580), which Reisner
  draws dashed and which the page must either explain or declare
- the north arrow drawn inside the chapel, pointing right, and the word "Plan" under the figure
- the figure is captioned "Fig. 118. G 7550" and is the chapel plan that Porter and Moss cites

What the figure does NOT show: the decorated walls and their scenes. It is a plan only, so the
wall-by-wall section of the page will rest on Porter and Moss's places and on Reisner's text, and
say plainly where no plate exists.

## Next pass, in order

1. Trace Fig. 118 at 400 dpi from the runs above: chapel rectangle, doorway/step, stair, core
   courses, dashed area, north arrow, scale bar.
2. Build the record (owner, places, texts, silences, slots) and both plan compositions.
3. Render, capture at a real 390 and at 1440, count «صورة مطلوبة» and img tags.
4. Fix G 7760's «مضبوطاً» in the same archive and name it in the manifest.

## Draft trace (not in the batch, 2026-12-13)

/downloads/giza/g7550-plan-draft.svg is a machine-assisted first pass: the figure's rectilinear
lines were extracted from the 400 dpi crop by morphological filtering (horizontal and vertical runs
of 40 px or more, components over 50 px), then emitted as 65 SVG lines at 1/4 scale, viewBox
374.2 x 297.5. /downloads/giza/draft-view.png is how it renders.

What it already matches: the chapel rectangle, the masonry courses around it on three sides, the
stair at the bottom right with its treads, and the long outer lines.
What it does not yet carry, and the next pass must add or declare:
- the north arrow drawn inside the chapel (it is a short arrow, below the run length that survived);
- the dashed rectangle at the top left (dashed strokes break the run filter);
- the scale bar 0 to 3 m (excluded on purpose, to be drawn as its own element at the right scale);
- the printed word "Plan" and the figure caption, which belong to the plate, not to the drawing.

Decision to make next pass: whether the page's drawing is this extracted line set (faithful, and
the caption would say it was traced from the figure's lines at 400 dpi) or a hand simplification in
the manner of the other pages. The extraction is closer to the plate, so it is the better base, but
it must be checked element by element against the plate before it goes anywhere near the batch.

## Draft 2 and draft 3 (2026-12-13, still not in the batch)

- draft2 (/downloads/giza/g7550-plan-draft2.svg): the 65 long segments plus the north arrow, the
  dashed rectangle and the scale bar drawn by hand from measurements. The arrow shaft runs x 490 to
  769 at y 260 with the head at 762 and the printed N at 784-802; the dashed rectangle sits at about
  x 424-607, y 55-140; the bar runs x 232 to 708 at y 1044 with its ends at 232 and 708, which is
  476 px for three metres.
  Compared side by side with the plate (/downloads/giza/cmp7550-draft.png): the structure is right
  but many masonry blocks stay open, because a 40 px minimum run drops their short edges.
- draft3 (draft3.html, /downloads/giza/cmp7550-draft3.png): same extraction with the run minimum
  lowered to 16 px. The blocks close up and the drawing starts to read like the plate - but the
  filter now also picks up the printed lettering, so the word "Plan" comes through as line
  fragments, along with marks under the scale bar.

Conclusion for the next pass: the extraction is a good base and it is honest (the caption would say
the lines were taken from the figure at 400 dpi), but it needs a text mask over the word "Plan", the
letter N, the bar's numerals and the figure caption, and a hand pass to close the blocks the filter
still breaks. Do not put any of these drafts in the batch until that is done and checked element by
element against the plate.
