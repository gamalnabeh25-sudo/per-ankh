# Tomb section pattern (per-ankh)

One tomb = one JSON record = one section. A new tomb is a new file, never new markup. A new site is the same pattern with `site_id` changed.

## Files

- `tomb-section-spec.md` — this file.
- `render_tomb.py` — JSON to standalone HTML. No build step, no framework, one function.
- `bh-02-amenemhat.json` — the first finished record (Beni Hassan 2).
- `bh-02-amenemhat.html` — what the renderer produces.
- `beni-hassan-inventory.md` — the 39-tomb inventory with status and reasons.

## Record shape

```json
{
  "schema": "per-ankh/tomb-section/1",
  "tomb_id": "site-slug-NN",
  "site_id": "site-slug",
  "tomb_number": "2",
  "numbering_source": "publication, year, pages",
  "title_ar": "", "subtitle_ar": "", "badge": "موثّق | محل خلاف | لم يُتحقق منه",
  "status": "documented | partial | blocked",
  "facts": [{"k": "", "v": ""}],
  "lead_ar": "",
  "sections": [{"id": "", "title": "", "paras": ["... [1] ..."], "refs": [1]}],
  "silences": ["..."],
  "image_slots": [{"id": "", "shows_ar": "", "wall": "north|south|east|west|ceiling|null", "kind": "photo", "plate": ""}],
  "sources": [{"n": 1, "lang": "arabic|foreign", "author": "", "title": "", "year": 1893, "where": "", "url": "", "licence": ""}]
}
```

## Rules the renderer and the record enforce

1. `numbering_source` is mandatory. A number without the publication it comes from can point at the wrong tomb.
2. Citations are numbers in the text (`[1]`) and a numbered sources block at the end, Arabic sources first, foreign after. No inline source names, no captions.
3. `silences` is a required field, not an optional one. What the source does not say is written down, so a gap is never filled by the next agent or by a later editor.
4. One `image_slot` per wall plus facade, shrine, ceiling and setting. Each slot says what it must show and which wall it belongs to, so a photograph can be filed without a caption under it.
5. `badge` follows the site's three evidence labels. A record with `status: blocked` is not rendered as a section at all; it stays in the inventory.
6. Wall orientation follows the tomb's own plan, and the plan schematic in the page states which wall is which. Where two publications number a wall differently, the section says so.

## Adding a site

Same record, `site_id` and `numbering_source` changed, `facts` and `sections` written from that site's publications. Giza is the next one: private tombs (the mastaba fields) use the same shape, with `tomb_number` replaced by the tomb's designation (e.g. G 2000, LG 30) and the numbering source naming the expedition publication.

## Plan artefacts: two kinds, never the same label

A tomb page may carry one of two drawings of the chamber. They are different kinds of evidence and must not look alike or share a word.

**Measured plan** (tomb 2 is the only one so far). Traced from a plate that prints dimensions; geometry generated from those numbers at one unit = one inch; a ruled scale bar; the figure and its labels cannot disagree because the same numbers drive both. Caption credits plate, draughtsman and date, states entrance side and shrine side, and says when the plate carries no north arrow.

**Key plan** (tombs 15 and 17, Newberry's in-text figures). What it is: the chamber as Newberry drew it, with his wall letters kept exactly as he set them, because his wall descriptions are keyed to those letters. What it is not: a survey. No dimensions are printed anywhere on it. One line above the drawing says what it is and what it is not, and the page names it differently from the measured plan so a reader cannot assume the same kind of evidence behind both.

Rule: if the key plan's letters are unreadable or the figure is a rough sketch, the page omits it and says why rather than tracing a guess. Before drawing, check that the figure's letters match the letters used in the volume's wall descriptions; if the volume re-lettered between figure and text, print both and choose neither.

## Labels in a plan SVG: measure, do not estimate

A dimension label written with `text-anchor="start"` inside a group that carries `direction="rtl"` runs leftward from its x. Its x is the label's right edge, not its left. Every label in a plan should therefore use `text-anchor="middle"` and be placed by its centre, and the result should be measured rather than eyeballed.

Measure it in the browser at the shipping width: open the page, map the text element's screen box back into the SVG's user units through the SVG's own CTM, and check the box against the lines it must not cross. On tomb 15 the length label was found to span 424.4 to 575.4 in user units, crossing both the chamber wall at 487.9 and its own dimension line at 545, which no screenshot review had caught. The dimension line and label were moved into the right margin, and the numbers re-measured.

The same check belongs on every plan: the dimension labels, the room names, and the scale bar's own labels, against the walls and lines nearest them.

## Plate against text: both directions get printed

A tomb page has two kinds of witness, the published plate and the published text, and they are not the same witness. The rule, both ways:

- Where the plate draws something the text does not mention, the page says the drawing is the only witness. Tomb 15's shrine doorway is the worked case: Fraser draws it as two jambs and a stub of door leaf, and Newberry's text says only that the shrine is "excavated" in the south-eastern corner. The page says the doorway rests on the plate alone rather than putting it on him.
- Where the text says something the plate does not draw, the page says that too, in the same breath, instead of letting the reader assume the drawing covers it.
- Where the two disagree outright, both are printed and neither is chosen: eight openings drawn against seven pits described, the plate's letters A and B against the text's M, N and O, six bases drawn against two columns described.

Never let a sentence carry a source's authority for something the source does not say. A paraphrase that adds a wall, a door or a dimension the source never gave is the failure mode to watch for, and it reads perfectly well, which is why it survives review.
