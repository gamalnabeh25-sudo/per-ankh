# /3d/djoser-interior/ — مقطع هرم زوسر

A section through the Step Pyramid: the shaft, the burial chamber, the galleries, drawn in
three.js with every Arabic label as live DOM text projected into the scene, so it stays
legible at 390 rather than being baked into a texture.

## Things not to "fix"

**The label colours are two kinds, on purpose.** In the label table in `app_djoser.js`:

- `m: true` is a built part of the monument and renders as a navy pill.
- `s: true` is a schematic annotation (bedrock, not architecture) and renders as class
  `sch`, the same teal the page key uses for «تخطيطي».

The teal means the same thing in the labels and in the key. A whole-site appearance pass
will find one teal label among navy ones and normalise it; that would break the meaning.
See the comment above `var LABELS`.

**One label at a time on narrow screens** is `drawLabels()`, not a bug: under a 620px
stage it shows the nearest main part and switches on `pointerdown`.

## Dependencies

`three.js` loads from `/assets/vendor/three.min.js`, the copy the site already vendors.
Do not add a second copy beside this page.
