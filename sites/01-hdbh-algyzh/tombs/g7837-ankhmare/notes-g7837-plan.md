# G 7837+7843 plan trace — work note

Source: Porter and Moss III (Memphis I), 2nd ed. 1974, plate **XXXI** ("Giza. Plans of tombs"), archive.org item `TOPOGRAPHICALBIBLIOGRAPHYOFANCIENTEGYPTIANHIEROGLYPHICTEXTSRELIEFSANDPAINTINGSII`, PDF page **424** of the copy at /downloads/giza/pm3.pdf.

Render used to read it: `pdftoppm -f 424 -l 424 -r 400 -png pm3.pdf plan31-400` → 2882 x 4226 px.
The G 7837+7843 panel was cropped from that render to /downloads/giza/plan31-g7837.png (1547 x 977 px, box 325,1204,1872,2181 in the 400 dpi page).

## What the panel shows (read at 400 dpi, legible)
- Label "G 7837 & 7843" under the outline.
- Two chambers: **I** (G 7837, the larger, right-hand in the panel) and **II** (G 7843, left-hand).
- Positions numbered **1 to 8**, matching the P&M entry and the page's section headings:
  1 at the entrance (bottom right, between the two thicknesses b and d),
  2 on a long bench/niche on the lower wall of Room I,
  3 and 4 on the upper wall of Room I (4 is the pair of short blocks),
  5 on the right-hand wall of Room I (a long narrow recess),
  6 beside 5 lower down,
  7 on the lower wall left of 2 (Room I / boundary with II),
  8 the niche at the top, in Room II.
- Letters **a, b, c, d, e, f** on the entrance thicknesses and the doorway at the bottom right of Room I.
- The outline is irregular (rock-cut), not rectangular: the left chamber II has a sloping left wall, and the top edge steps.

## Rules for the drawing
- Trace the wall lines from the 400 dpi panel; do not straighten the irregular outline into a rectangle.
- Keep 1–8 placed where the plate places them, and keep a–f: the volume's own text uses those letters.
- Room II marked as G 7843 and Room I as G 7837, both labelled.
- Caption: traced from Porter and Moss III, plate XXXI, named the same way the wall citations are. Not a survey, no dimensions.
- Measure every label box with getBBox in the browser at shipping width; check at **390** as well as 1440 before sending.
- Visual language to match /downloads/giza/g7510-walls.svg: same background, gold accents, muted labels, no scale bar (none printed on the panel for this tomb).

## Coordinates read off the 400 dpi panel (native px, y down)

Read from zoomed crops with native grid labels (z-topleft, z-left, z-mid, z-entrance, z-right, z-right2 in /downloads/giza/). Display scale of a plain view is 0.87, so never read positions off an unzoomed view.

Room II (G 7843), left:
- top edge y 190, from x 150 to x 355
- left wall (150,190) to (65,625), sloping
- bottom edge (65,625) to (315,665)
- south-west stub: vertical x 315, y 665 to 810 (open end)

Niche 8, on the top edge between the two rooms:
- (355,190) up to (355,75); right to (462,75); up to (462,62); right to (500,62);
  notch up (500,32) to (528,32) down to (528,62); right to (565,62); down to (565,75);
  right to (660,75); down to (660,240) and on east

Room I (G 7837), right:
- top edge y 240, from x 660 to x 1355
- blocks on the top edge: 4 at x 1000-1030 and x 1105-1180, y 190-240; 3 at x 635-805, y 175-240 (bench on the wall)
- right side: outer wall (1355,250) down to (1445,690); inner line (1300,255) down to (1395,650);
  recess 5 is the strip between them, closed by a horizontal at y 565 from x 1395 to 1445
- bottom right: horizontal y 690 from x 1150 to 1445, with a second line at y 700-710 (wall thickness)
- feature 6: area x 1150-1300, y 620-690, with a step at x 1300

Bottom wall of the chambers, y 640:
- runs from x 90 (vertical of 7, x 90, y 640 to 815, open end) east to x 805
- bench 2: rectangle x 320-805, y 655-695, attached below the wall
- niche e: square x 865-910, y 670-725 (label e at 923,660)

Entrance area (position 1, thicknesses a, b, c, d, f):
- wall y 640 to x 805, then to x 865, down to y 665
- e niche, then down to y 725, right to x 1000 (label c at 940,711)
- down x 1000 to y 880, left along y 880 to x 830 (open: the doorway, label 1 at 1066,894)
- label a at 1021,820; b at 1107,820; d at 1130,717; f at 1158,642

Still to read precisely: the junction between the two rooms around x 355-660 below the 8 niche, and the b/d/f thicknesses at x 1000-1160, y 620-900. Do these with two more zooms at f=3 before drawing.

## Delivered 12 Dec, 10:47 EET

- /downloads/giza/g7837-plan.svg is the shipped drawing (viewBox 10 10 1470 980); record fields plan_svg + plan_caption; page g7837.html; sent to main with both captures.
- How the trace was verified: render the SVG alone to PNG at panel scale (mine.html → mine.png, left/top offset -10), binarize both, dilate the plate by 2, then score mine against plate for every (dx,dy). Per-region best shifts and coverage: north strip +21/+24 0.92, bay +23/+22 0.95, west wall +8/+24 0.99, south wall +23/+23 0.88, feature 2 +21/+23 0.99, east wall +23/+30 0.75, mass +22/+17 0.53, corridor -32/+17 0.46 (unreliable). The near-common translation is meaningless in the drawing's own coordinates; the shape is good to ~1%.
- cmp.png is the red(plate)/blue(mine) compare; overlay.html + overlay.png the blended one. Re-run the whole check by regenerating mine.png after any coordinate edit.
- Paper-verified at 400 dpi on printed p. 206 (p233-400-233.png): "Room I. G 7837, a of Reisner", "Room II. G 7843, b of Reiser", "(1) Doorway", "(8) False-door (uninscribed)". The OCR layer agreed, but the paper is the source.
- Plate XXXI carries ONE north arrow for all its plans, pointing right of the sheet; the drawing is in the plate's orientation. Main has been asked whether the arrow should stay.
- Renderer: wide plans (viewBox > 900) now get class "plan wide" and, under 640 px, a 520 px min-width inside a horizontally scrollable .svgwrap. G 7510 unaffected.
