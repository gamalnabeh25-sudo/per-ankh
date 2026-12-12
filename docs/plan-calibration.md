# Plan calibration record

Every measured plan on this site is scaled off the scale bar printed on its own plate. This file records the bar so anyone can re-derive every number from the same scan.

Method: the plate is rendered from the Internet Archive scan of Newberry, *Beni Hasan* II (`https://archive.org/details/BeniHasanvols.12`). The exact render every coordinate below refers to is made by

    pdftoppm -f 105 -l 105 -r 400 -gray -png bh2.pdf P2-400-105.png

from that PDF, giving a 4455 x 5359 px page. Coordinates are meaningless without that command: a render at any other resolution rescales every number here. Pixel positions below are in that 400 dpi render of the page, x to the right, y down, origin at the image's top-left corner. A ruler's decade ticks are found by summing dark pixels along the bar's column; the printed labels are read from a 600 dpi crop rotated to horizontal.

## Plate II — Tomb No. 15, "Plan and Sections" (G. W. Fraser)

Bar: vertical, in the middle of the page at x ≈ 2020-2080.

- Labels, read left to right on the rotated crop: 0, 10, 20, 30, 40, 50 — feet. Minor ticks are single feet.
- Decade ticks (y at 400 dpi): 2338, 2551, 2764, 2976, 3184 (the 10, 20, 30, 40 and 50 marks).
- Spacing between decade ticks: 211.5, 213, 212, 208 px → mean 211.1 px per 10 ft.
- **21.1 px = 1 foot at 400 dpi.** (On the printed page that is 0.0528 in per foot, about 1:227.)

Chamber, measured in the same render:

- Interior rectangle: x 734.5 to 1764, y 638.5 to 2005.5.
- Width 1029.5 px = **48.8 ± 0.5 ft**; length 1367 px = **64.8 ± 0.7 ft** (about 14.9 by 19.8 m).

Features, same render, in px and in feet. The table uses top, bottom, left and right of the plan as drawn; the compass reading is stated once, in the orientation paragraph below, and is not repeated per row. Feet are given to 0.1 ft, which is the limit the tolerance allows.

| feature | px | feet |
|---|---|---|
| chamber interior | x 734.5-1764, y 638.5-2005.5 | 48.8 by 64.8 |
| architrave lines (two dashed) | y 960 and y 1000 | 15.2 and 17.1 from the top wall |
| column base 1 (circle, r 30 px) | centre (1030, 985) | 14.0 from left, 16.4 from top, r 1.4 |
| column base 2 (circle, r 35 px) | centre (1320, 990) | 27.7 from left, 16.7 from top, r 1.7 |
| shrine chamber, outside the right-hand wall near the top | x 1755-1815, y 875-945 | 2.8 by 3.3, at 11.2-14.5 from the top wall |
| entrance doorway in the bottom wall | x 1085-1150 | 3.1 wide, centred 17.8 from the left wall |
| floor openings (eight drawn) | left row x 805-895: y 1160-1240, 1400-1470, 1490-1560, 1690-1770, 1855-1930; right row: A x 1385-1520 y 1155-1250, B x 1380-1490 y 1390-1470, one unlettered x 1465-1550 y 1740-1820 | left row 4.3 wide, A 6.4 by 4.5, B 5.2 by 3.8 |

Two things the plate and the text do not agree on, both printed rather than resolved:

- The plate draws **eight** rectangular openings in the floor; Newberry's text says there are **seven** mummy-pits, of which M, N and O have been cleared. The page prints both counts.
- The plate letters only two of them, A and B. The text identifies A as the pit it calls M, whose plan and sections are Plate III. The other six carry no letter on the plate and are drawn unlabelled.

Orientation: the plate has no north arrow. East is at the top and south at the right. Two things fix it: Newberry describes the east end as the part divided off by the two columns and places the shrine in the south-eastern corner, and the plate draws exactly those two features at the top and the top-right. The entrance is therefore in the bottom wall, which is west.

That is not the back of the tomb, and it is worth writing down because it reads wrong at first glance. The hill at Beni Hasan is, in Newberry's own words, "a link in the long chain of cliffs which bound the eastern edge of the Nile valley" (Part II, General Notice of the Tombs). The cliff face therefore looks west over the valley, and a tomb cut into it opens west, toward the river and the cultivated land. East is the direction driven into the hill, and that is where the shrine sits. Entrance west, shrine east, and the plate's top-is-east all hold at once.

## Tolerances

Every measurement here carries one, and it has two parts.

- **Scale.** The five decade ticks are not perfectly evenly spaced on the scan (211.5, 213, 212, 208 px). Mean 211.1 px per 10 ft, standard deviation 2.1 px, so the scale itself is uncertain by about 1.0 %.
- **Edge reading.** Each wall edge can be placed to about ±1 px, so a dimension taken between two edges carries ±2 px, which is ±0.1 ft at this scale.

Combined (in quadrature) that gives ±0.5 ft on the 48.7 ft width and ±0.7 ft on the 64.6 ft length, the scale term dominating. Anything drawn from this plate is quoted to a tenth of a foot at most, and the pages give it in metres as a round number: «نحو 14.9 × 19.8 م» (48.8 ft is 14.87 m and 64.8 ft is 19.75 m, so the rounded pair is 14.9 by 19.8, not 14.8 by 19.7), never as a bare precise figure. Each dimension is printed with its own tolerance, half a foot on the width and seven tenths on the length, never a single figure standing for both.

## The shrine doorway on this plate

The plate draws the shrine as a chamber cut in the rock outside the right-hand wall near the top, with a small doorway where it meets the hall, drawn as two short jambs and a stub of door. Read at 4x on the render above, at x 1755-1815, y 875-945.

Newberry's text does not describe that doorway. He says only that the shrine is "excavated" in the south-eastern corner of the main chamber (p. 45). So the doorway is the plate's evidence alone, and the page says so rather than attributing it to him.

An earlier draft of this file said the plan showed "a cross wall near the north end carrying an arched doorway and a round feature, and the entrance at the south". That was written before the walls were measured off the line itself, and it is wrong: there is no cross wall, the round features are the two column bases, and the entrance is in the bottom wall. It is struck rather than corrected because a successor should not inherit it.

## Plate IX — Tomb No. 17, "Plan and Sections" (G. W. Fraser)

Not yet calibrated. Its bar sits beside the exterior elevation and is much shorter than Plate II's; it must be read the same way and recorded here before any figure for tomb 17 is drawn.

## Plate IX — Tomb No. 17, "Plan and Sections" (G. W. Fraser): bar found, scale NOT yet established

The bar is vertical, in the lower left of the plate beside the "Exterior Elevation" caption, at x ≈ 2225 in the same 400 dpi render.

- Bar runs from y 3674.5 to y 4447.5, so 773 px long.
- Tick centres, in px from the top: 3674.5, 3699.5, 3728.5, 3753.5, 3780.5, 3809.5, 3834.5, 3914, 3941, 3966, 3993.5, 4022.5, 4047.5, 4126.5, 4180.5, 4235, 4264.5, 4289.5, 4316.5, 4343.5, 4368.5, 4422.5, 4447.5.
- Spacing between neighbouring ticks is 25 to 29 px, mean about 27. Some ticks are missed where a label sits over the bar, which shows up as the 54 and 79 px gaps.
- 773 px at 27 px per tick is about 28.6 intervals, so if the ticks are single feet the bar represents roughly 30 ft.

**The labels are not legible in this scan.** At 800 dpi the digits above the bar are still only smudges, and they are what would say whether the ticks are feet, and where zero sits. So the scale of Plate IX is not established, and no figure for tomb 17 may be drawn from this plate until it is. The 30 ft reading above is a hypothesis from tick count, not a reading, and it is recorded here as a hypothesis.

Ways to settle it, in order of cost:

1. A higher-resolution scan of the same plate. The Internet Archive copy is the limiting factor, not the rendering.
2. The separate folio edition of the plates, which is sometimes scanned at a higher resolution than the text volume.
3. Cross-check against the drawing itself: Newberry's text says the main chamber of tomb 17 is "nearly square", so whatever scale is adopted must make the chamber's two dimensions nearly equal. That is a consistency test, not a substitute for reading the bar, and it may only be used to reject a candidate scale, never to produce one.

**Not in hand.** Everything used here is the Internet Archive text volumes (`bh1.pdf`, `bh2.pdf` from `https://archive.org/details/BeniHasanvols.12`). The separate folio edition of the plates has not been seen or searched for. If the tomb 17 scale ever matters enough to chase, that is the thing to chase, and it is a search for a different scan, not a better look at this one.

Also to settle on this plate, as it stood before the plan was measured: whether the six bases drawn agree with the text. They do. See the correction below.

## Plate IX — two corrections made when the plan was drawn (12 December)

**The render.** Plate IX's coordinates below are in the same 400 dpi render as Plate II, made by

    pdftoppm -f 121 -l 121 -r 400 -gray -png bh2.pdf P9-400-121.png

giving 4500 x 5384 px. Re-measured on that render when the plan was drawn: west wall x 1066, east wall x 2304, north wall y 604, south wall y 2300, the dashed division y 1596. The values in the section below were read on the same render and hold within a few pixels.

**Correction 1: there is no six-bases-against-two-columns disagreement.** An earlier note in this file said the plate draws six round bases while Newberry's text describes two columns with antae, and called that a disagreement about structure. That was wrong, and it was wrong because the text was misquoted. Newberry on tomb 17 (p. 54) says the eastern end "is crossed by two rows of three quatrefoil columns of the lotus-bud type (see Pl. x.), two of which are still intact". Two rows of three is six. The plate's six bases and the text's six columns agree, and the page says so.

**Correction 2: Newberry does not call tomb 17's chamber "nearly square".** His words for this tomb are "In plan the main chamber is rectangular". The "nearly square" phrase belongs to other tombs in the volume, and it had been attached to tomb 17 by mistake, which is what made the outline's 1 : 1.37 ratio look like a contradiction. It is not one: 1 : 1.37 is rectangular. The consistency test against "nearly square" is therefore void for this tomb and must not be used on it.

**What is drawn, and in what units.** `bh17-plan.svg` is drawn in the plate's pixels at 400 dpi, one SVG unit to one plate pixel, with no feet anywhere, because the bar's digits are not legible. The figure states that on its face. Measured from the wall lines: 1238 px wide by 1696 px long, 1 : 1.37. Column bases at (1373, 924), (1699, 920), (2028, 919), (1376, 1323), (1693, 1327), (2026, 1326), radius about 80 px. Two floor rectangles at x 2030-2207, y 1409-1584 and x 2075-2249, y 2021-2161, which the plate does not label and which are not assigned to the two mummy-pits Newberry mentions. Entrance gap in the bottom wall at x 1550-1600. Section line A-B at x 1606.

## Plate IX — what the plan draws, in pixels (no feet until the scale is settled)

Read from a 400 dpi render with a 100 px grid laid over it. All px, x right, y down.

- Chamber walls, measured from the line itself rather than from a grid render: west wall x 1071 (a solid line carrying 1233 px of ink between y 700 and 2200), east wall x 2300 (the line where the hatched rock begins, confirmed at 2x), north wall y 601, south wall y 2301. So the outline is **1229 px wide by 1700 px tall, a ratio of 1 : 1.38**.
- A dashed line runs across the full width at y 1597, dividing the outline into an upper part 1229 by 996 (1 : 1.23) and a lower part 1229 by 704. The west wall steps out between y 1310 and 1360.
- Six round bases in two rows of three. Upper row at y ≈ 890, lower row at y ≈ 1300, radius about 60 px. The bases sit on two dashed lines that run the width of the chamber at those heights.
- Two rectangles on the east side: one at x 1880-1960, y 1600-1680, and a larger one at x 1900-2010, y 2090-2170.
- Entrance at the foot of the plan, x 1600-1640.

The ratio is the first thing to note against Newberry's «nearly square», and it does not fit. The whole outline is 1 : 1.38 and the upper part alone, cut at the dashed division, is 1 : 1.23. Neither is nearly square. So that line in the text cannot yet filter candidate scales: it would be tested against an outline not yet correctly identified. Which part of this plate is the main chamber comes before the scale.

An earlier pass put the east wall at 2185 and the top at 630 by reading a downscaled grid render; the lines themselves are at 2300 and 601. Read lines from the 400 dpi image, never from a resized preview.

Still open on this plate, in order: the printed scale (bar labels, or a ratio printed in the margin or caption if one exists), then which part of the outline is the main chamber, then the six bases against the text's two columns.

## Plate IX — what the section says about the plan's dashed line

The longitudinal section on A-B is drawn on the same plate, beside the plan. Read at 400 dpi:

- The roof line runs unbroken along the length of the hall, and the two architraves carried on the columns stand under it at the two positions where the plan draws its dashed lines at y 890 and y 1300.
- At the far end the space is closed by a wall, and beyond that wall is the shrine, with a small doorway cut through.
- Nothing in the section shows a wall standing at the plan's dashed division at y 1597. The division is not a wall.

Tentative conclusion, to be confirmed at higher resolution before it goes on a page: the hall is one roofed space divided by architraves, and the far end is divided off by the columns nearest the shrine, which is what Newberry's text describes. The plan's dashed division is then a floor or ceiling feature, not a wall, and the main chamber is the whole outline.

If that holds, the main chamber comes out at 1229 by 1700 px, 1 : 1.38, and Newberry's «nearly square» is loose language rather than a measurement. That is worth saying on the page in those words instead of bending the drawing to fit the phrase.
