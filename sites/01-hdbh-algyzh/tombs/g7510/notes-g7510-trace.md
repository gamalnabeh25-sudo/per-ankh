# G 7510 traced measured plan from Flentye Fig. 4 — work notes (12 Dec 2026, 16:44)

Main approved (16:42): replace the schematic with a measured plan traced from Fig. 4, own commit,
caption credits "Barbara Harper after Reisner 1942: 213, fig. 122", carries a ruled scale, and no
dimension comes from anywhere else. Keep the schematic in place until the traced version renders
and I have looked at it, then swap in one commit. Phone version authored as its own file per width;
do NOT change the shared renderer's 900-unit scroll threshold.

Plate: Flentye 2007, Fig. 4 = "Plan of the Chapel of Ankh-haf (G7510). Drawing by Barbara Harper
after REISNER 1942: 213, fig. 122." Source image: /downloads/giza/fl14-14.png (400 dpi render of
PDF page 14 = printed p. 294). Frame box on that image: vertical frame lines x=277 and x=1190,
top frame y=525. Figure occupies roughly x 277-1190, y 525-1200.

## What is settled

- The plate carries a north arrow pointing right and a scale bar labelled 0, 1, 2, 3 M.
- North-right agrees with the text's own axis (south false door = Ankh-haf, north = Hetepheres on
  the west wall, Flentye 2007: 294).
- The text's only printed dimensions: 7.55 x 1.65 m (REISNER 1942: 212 (4), quoted by Flentye).

## The open problem that stopped the trace (do not skip)

1. The scale bar's marks are NOT evenly spaced in this reproduction. Vertical marks detected in
   the bar band sit at x = 800, 859, 928, 1007, 1082 (spacings 59, 69, 79, 75 px), and the dotted
   segment of the bar runs x 734-801 at y 630. So the bar cannot be read as 1 m = a fixed number of
   pixels without a proper look at a higher-quality copy or the original REISNER 1942 fig. 122.
2. The obvious long narrow element at the top of the figure measures about 380 px by 45 px, a ratio
   near 8.4:1, while the chapel is 7.55 x 1.65 m, a ratio of 4.58:1. So that element is probably
   NOT the chapel floor plan (it may be a wall band with a row of niches below it). The chapel has
   not yet been identified with confidence on the plate.

## Method to use (tomb-2 precedent in tomb-section-spec.md)

Trace geometry from the plate; take the SCALE from the text's printed 7.55 x 1.65 m, not from the
plate's bar. That is what the spec's measured-plan rule describes ("traced from a plate that prints
dimensions; geometry generated from those numbers"). The page then says plainly that the plate's own
bar is irregular in this reproduction and was not used for scale. If the two cannot be reconciled,
print both and choose neither (trap 9 / the plate-against-text rule).

## Next concrete steps

1. Extract the plate's line work programmatically (threshold fl14-14.png, find horizontal/vertical
   runs inside the frame box) and produce a segment list in pixel coordinates.
2. Identify the chapel: the room whose drawn proportions come closest to 4.58:1, and check it
   against the article's description (two false doors on the long west wall, south one larger;
   central offering-table and viewing scene).
3. Build the SVG from the segment list, one unit = one cm, with a ruled scale bar drawn from the
   text's dimensions, the north arrow kept and cited to the plate, and labels measured by getBBox
   at the shipping width before rendering (trap 7).
4. Phone variant: separate file per width (390), authored, not a renderer threshold change.
5. Render at 1440 and 390, inspect both, then swap into g7510.html in one commit and re-send the
   set to main with the schematic noted as replaced.
