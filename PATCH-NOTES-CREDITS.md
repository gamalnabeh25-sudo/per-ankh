# Image sources: one block per page, inside the references

Base: `6603a00f` + the 15-banner patch (`8f3832ce6`). 14 pages touched; `01-hdbh-algyzh` already had its
17 lines and is unchanged.

## What this patch does

1. **One line per gallery image**, inside a `<details class="imgsrc">` block placed at the end of that page's
   existing المراجع (`details#refs`) section. 199 lines in total, one per image, grouped by gallery
   (gallery name + its image count, then its lines).
2. **One licence summary at the top of each block**, once per page, not per image: for example
   `رخص الصور في هذا القسم: ملكية عامة · CC0 · CC BY 2.0 · CC BY 3.0 · CC BY 4.0 · CC BY-SA 2.0 · CC BY-SA 3.0 · CC BY-SA 4.0`.
3. **Nothing under any image.** No caption, no credit line, no source line is attached to a photograph on the page.
   Measured on the tree: 199 lines inside the `imgsrc` blocks, **0 lines anywhere else**.
4. The gallery viewer is **unchanged** by this patch: no credit line under the open photograph. The full record
   stays behind the ⓘ button, and every image keeps its line in the page's sources block.

Per page: 02 25 · 03 26 · 04 10 · 05 12 · 06 7 · 07 6 · 08 17 · 09 16 · 10 20 · 11 4 · 13 18 · 14 14 · 15 12 · 16 12 = **199**.
Each page's line count equals its gallery item count.

## Collapsed on screen, open in print

The block is a `<details class="imgsrc">` with the summary `مصادر الصور (N صورة)`, N being that page's image count.
It sits inside `details#refs`, which is itself a closed accordion panel, so it is hidden twice over on screen.
Its content stays in the DOM.

```css
@media print{
  details#refs::details-content,details.imgsrc::details-content{content-visibility:visible!important;display:block!important}
  details#refs>.pbody,details.imgsrc>ul{display:block!important;content-visibility:visible!important}
  details.imgsrc>summary{list-style:none}
}
```

Print test on `03-dhshwr` (26 images): the PDF carries all 26 lines.

## Attribution rules applied

- `sahw-07`, `sahw-10`: "Aoswch (رافع الملف الأصلي، ويكيبيديا الألمانية)" - an uploader, not claimed as the photographer.
- `sahw-08`: the source is named, with no claim of authorship.
- `amun-12`, `wnys-15`, and any Fortepan file: the museum or archive is named as the holder, not the photographer.

## Field cleaning (v2)

Every line was rebuilt from the record, not from the old text:

- **Author**: the location suffix is dropped (`Carole Raddato from FRANKFURT, Germany` → `Carole Raddato`,
  `Rüdiger Stehn from Kiel, Deutschland` → `Rüdiger Stehn`, `Jorge Láscar from Melbourne, Australia` → `Jorge Láscar`,
  `Matjaž Mirt from Krško, Slovenia` → `Matjaž Mirt`, `Marie Thérèse Hébert & Jean Robert Thibault from Québec, Canada`
  → `Marie Thérèse Hébert & Jean Robert Thibault`); the `User:` prefix is dropped (`User:LorisRomito` → `LorisRomito`,
  `User:MatthiasKabel` → `MatthiasKabel`); the derivative-work string is simplified
  (`Meidoum_pyramide_006.JPG: Neithsabes derivative work: JMCC1 (talk)` → `Neithsabes (عمل مشتق: JMCC1)`).
- **Usernames kept exactly as published on Commons**: `DominicPerryEgyptPodcast` and `Leon petrosyan` are the
  account names in the file metadata (checked against `imageinfo.extmetadata` for both), not typing errors.
- **Latin tokens isolated**: author and licence sit in `<span dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">`,
  so a licence is never split by the line break and never reordered by the bidi run. The same wrapper is applied to
  every token in the licence summary line.
- **17 descriptions were raw Commons text** in English, German, French or Hungarian (`Great hypostyle hall, Karnak`,
  `Temple d'Hatchepsout, Deir El Bahari`, `Karnaki templom, oszlopcsarnok`, a German Punt-relief paragraph, a
  Wikipedia paragraph, two bare camera filenames, one Wiki-Loves-Monuments boilerplate). Each was replaced by an
  Arabic description of the same subject, taken from the file's own subject or the photograph itself.
- **Two identical consecutive descriptions** in `09-alkrnk` (two frames of the same hypostyle scene, files 12 and 13)
  were differentiated.

## Base and diff hygiene

- **Base: `00998152d`** (the tip of `origin/main` when this patch was rebuilt on top of the banner patch, 23/12 12:27). Not an older sha.
- Rebuilt on that base, not rebased blindly: the 14 pages were regenerated from the new tip.
- **Nothing outside the credits is touched.** Per page the diff contains exactly two insertions:
  one `<style>@media print` line (forces the refs and credits blocks open when printing) and one
  `<details class="imgsrc">` block placed at the end of that section's `<ol class="refs">`.
  Proof: for all 14 pages, the patched file with those two insertions removed is **byte-identical**
  to `00998152d`. 14/14.
- The refs `<ol>` is a single long line in this repo, so `git diff` shows that line as replaced; the
  only difference inside it is the appended block (`git diff --word-diff` shows the insertion alone).
- Counts on the new base: 199 source lines, 14 licence-summary lines, 0 lines outside the blocks,
  `</html>` once per page, `gallery/` untouched.
