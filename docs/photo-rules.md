# Rules for a section banner photo

These are the rules the photo work is judged by. They come from the parent's instructions and from
mistakes that already cost a wrong frame.

1. **Read the monument's name inside the image, with your eye.** A search term or a file name is not
   evidence. Real, licensed, well-attributed photos have been put on the wrong site before.
2. **No people if a no-people alternative exists.** A person in the frame turns an archaeological page
   into a tourism page. A photo with visitors is acceptable only when it is the best available, and
   then the caption says so. Prefer the empty frame when there is one.
3. **No burned-in text or watermark.** Crop it out or drop the photo.
4. **Look at all four edges at 3x before writing "no people / no text".** If unsure, say unsure.
5. **Never two similar pictures on one page** (including the page's own cover).
6. **A documented card beats a weak photo.** A photo of a different monument is a wrong fact.
7. **Every rejection is recorded with its reason** in `data/sites/photos-<site>.json` under `rejected[]`.
8. **A Commons search that returns nothing is not evidence of absence.** `cf.search` returns `[]` on the
   API's `cirrussearch-too-busy-error`; check the raw response before recording "no free photo exists".
9. **A tomb number in a file name is not the tomb.** `G.7510`, `G.7650`, `G.7837`, `G.7851`, `G.7948`
   are also catalogue numbers in a French print collection: searching Commons by tomb number returns
   19th-century caricature lithographs and albums. Search by the tomb owner's name, or list the
   category (`Category:Giza East Field`, `Category:Giza West Field`) and take a tomb category.
10. **A museum object from the tomb is allowed when its provenance is documented** (Met object page,
   Digital Giza). Say in the caption that it is in a museum, not at the site. Without documented
   provenance it is a guess, and a guess does not go on a page.
11. **Read the file's own categories before you caption it.** `prop=categories` says what the uploader
    thinks the file is. `File:Tanis 019.JPG` looked exactly like the staircase down into the royal
    necropolis; its categories are `Nilometers in Tanis`. A filename plus a one-word description
    ("Tanis") is not identification.
12. **"Restored view" in a description means a drawing.** A reconstruction can be a figure inside the
    body text; it is never the banner of a section about a monument.
