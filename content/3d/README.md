# Per Ankh · 3D dimension — approach and worked sample

Worked sample: **Djoser's Step Pyramid, Saqqara** — six documented building stages, one interactive viewer.
Files in this folder:

| file | what it is |
| --- | --- |
| `djoser-step-pyramid.html` | the sample as one self-contained page (three.js and the site fonts are inlined). Open it anywhere, no server, no network. |
| `index.html`, `app.js`, `three.min.js`, `*.woff` | the same sample as separate files, for the build agent to wire into the repo. |

Nothing in the repo was touched. No page template was edited.

---

## 1. The decision

**Interactive viewer, built from documented measurements — not rendered imagery, and not scanned models of undocumented things.**

Two tiers, one engine:

1. **Monuments and architecture → a real-time viewer whose geometry is generated from published dimensions.** The numbers in the sources *are* the model. Where a source gives a plan and a height, the model is that. Where it gives nothing, the shape is drawn but the panel says "شكل تخطيطي" on that row. This is the tier that scales: every monument the site already documents can get one, at no download cost (below).
2. **Small artifacts (statues, stelae, coffins) → a real photogrammetry scan, or a photograph.** Never an invented model. A scan carries the surface the camera cannot reach; a hand-built statue is a drawing pretending to be evidence. Until an openly licensed, documented scan exists for an object, the artifact keeps its photograph.

Why not "high-quality 3D renders used as imagery": a render is a still image with a 3D production cost, and it can only be honest if a model already exists — so it adds cost without adding the thing the site is missing, which is *interaction with documented structure*. Renders remain useful as the static poster for slow connections and for the no-WebGL fallback.

Why not an interactive viewer for artifacts: a viewer is only worth its weight when the object can be orbited truthfully. For a statue, that means a scan. So: viewer for architecture, scan for objects, photograph otherwise.

## 2. What the sample proves

- **The construction sequence is the content, not decoration.** Six stages, each with the dimensions the sources give: M1 (63 × 63 × 8 m), M2 (double casing, top 0.65 m lower), M3 (eastward extension), P1 (four-step design, 163 × 147 cubits, abandoned at 2.5 m), P′ (200 × 225 cubits, six steps intended, abandoned after four), P2 (121 × 109.2 m, ~60 m, six steps).
- **Built vs designed is a visual language, not a caption.** Solid stone = what was built. Gold wireframe = a design that was abandoned. The 2.5 m stub of P1 next to the ghost of its four-step design says in one glance what a paragraph says in five lines.
- **A dispute is shown, not smoothed.** Hawass's ~43 m is drawn as a dashed level across the standing mass, labelled, and the panel names who holds which figure.
- **Every number carries its source and its status.** The panel prints the printed page, and marks each stage موثّق / تخطيطي / تصميم مهجور.
- **RTL and the site's own type.** PAKufi and Cinzel, the site palette (lapis `#173f68`, gold `#d8b56b`, papyrus, teal), labels projected from 3D onto the canvas, a plan strip drawn to one scale.

## 3. How it is produced at scale

One data file per monument, no per-page code:

```
data/3d/djoser-step-pyramid.json
  stages[]: { code, name, dims[[label, value]], badge, note, ref,
              plan{w,d}, solids[{w,d,h,steps,stone,tile}], ghosts[{w,d,h,steps}] }
```

The viewer (`assets/pa3d.js`) reads that file and builds everything. Adding a monument = writing its data file from the sources the page already cites. No modelling software, no asset pipeline, no 3D artist.

Per monument, the work is research, not craft:
1. Pull the documented plan dimensions, heights and building stages from the sources the page already cites (Dickinson/Lauer for Djoser, Petrie/Lehner for Giza, etc.).
2. Enter them in the data file, with the printed page for each figure.
3. Mark anything the source does not fix as schematic, in the data file itself.
4. Render, look at it, correct the silhouette, ship.

Realistic cost per monument once the engine is in place: a few hours of reading and data entry. The engine is already written; the sample is the engine.

Order of work I would propose (the pages with the strongest documented structure first): Djoser, Khufu (section + chambers), the Bent Pyramid (two documented slopes), Khafre (casing at the apex), then the Karnak hypostyle and Abu Simbel facades.

## 4. How heavy it is on a phone

Measured on this build, not estimated:

| item | weight |
| --- | --- |
| monument geometry, all six stages | **180 triangles** |
| whole frame, everything drawn | 388 triangles, **6 draw calls** |
| textures | 3 canvases generated at runtime (512², 512², 64²) — **0 bytes downloaded**, ~1.7 MB VRAM |
| 3D model files | none. There is nothing to download but code. |
| viewer code | `app.js` 31 KB raw, **9.5 KB gzipped** |
| page shell + CSS | 10 KB raw, **3.6 KB gzipped** |
| three.js | the one real cost: 160 KB gzipped, **shared and cached across every 3D page** |
| fonts | 0 extra — the site already loads PAKufi and Cinzel |

So the first 3D page costs ~175 KB gzipped once; **every monument after it costs ~13 KB**. Compare with one photogrammetry scan of an artifact: 8–40 MB, per object.

On the phone itself: pixel ratio is capped at 1.6, the shadow map drops to 1024², the dust field halves, and the camera frames the monument by both fields of view so a portrait screen shows the whole mass instead of cropping it. The scene is one shadow-casting light and one shadow-casting surface; there is no post-processing. A mid-range Android should hold 60 fps; if it does not, the first two switches are shadows off, then pixel ratio 1.

## 5. Integration notes for the build agent

- **No template edits needed.** The sample is a self-contained block: a canvas, an overlay div, a panel, a control row. It can sit inside a king page section as-is.
- **three.js version.** The site vendors r132 (`assets/vendor/three.min.js`). This viewer needs **r155 or newer** because it uses colour management (`outputColorSpace`); on r132 the render comes out washed. Vendor one shared copy (r160 module build or the r155 UMD) and reuse it for every 3D page. The code falls back to `outputEncoding` if the newer API is absent, but the tuned look assumes r155+.
- **Load it lazily.** Do not build the scene until the canvas is within ~200 px of the viewport (IntersectionObserver), so a page that is not looked at costs nothing.
- **Respect reduced motion.** `prefers-reduced-motion` should turn off the intro camera move, the auto-spin and the stage auto-play.
- **No WebGL / very old device.** Show the static poster image instead of a dead canvas.
- **Deep links for review.** `?stage=3` opens a stage, `?dispute=1` opens the 43 m overlay — useful for screenshots in review.

## 6. What is documented and what is schematic

Documented (Dickinson 2014, pp. 144–146, citing Lauer 1936a): the six stages and their order; M1 63 × 63 × 8 m, grey limestone, 0.30 m courses, 2.6 m casing, central shaft 28 × 7 m, 23,500 m³; M2 double casing 8.5 m, top 0.65 m lower than M1; M3 eastward extension, yellow limestone, accretion layers; P1 163 × 147 cubits, four steps, abandoned at 8 courses (2.5 m); P′ 200 × 225 cubits, six steps intended, abandoned after four; P2 121 × 109.2 × c.60 m, casing half a step (5 cubits), blocks 0.48–0.52 m, superstructure c. 330,400 m³; the 3.5 t granite plug and the 1.65 × 2.96 × 1.65 m burial chamber.

Schematic, and labelled as such in the page: the distribution of the steps (equal heights), the top platform proportion, the batter angle, the stone texture, M3's plan dimensions (the source gives no figure), the height of the abandoned designs, and the order of the two axes for P1 and P′ (the source gives the two measures, not their orientation).

Height: Lauer, Saleh and Nour el-Din give ~60 m; Hawass gives ~43 m (100 حقيقة مثيرة, p.59). The page keeps 60 m as the envelope and shows Hawass's figure as an overlay rather than choosing silently.

## 7. Sources

- Tessa Dickinson, *A Landscape and Materials-based Approach to Royal Mortuary Architecture in Early Third Millennium BC Egypt*, PhD thesis, UCL Institute of Archaeology, 2014 — pp. 144–146. PDF: https://discovery.ucl.ac.uk/id/eprint/1448710/7/DICKINSON%20PHD%20V1.pdf
- Lauer 1936a, 1962a (cited inside Dickinson, as above).
- The site's own Djoser page references, used unchanged for the 60 m figure and the Hawass dispute: سليم حسن ج1 ص217–220; عبد العزيز صالح ص131 و146 و154–165; نور الدين ص45 و84 و90 و212–213; حواس، 100 حقيقة مثيرة ص31–32 و59 و63 و92; The Met, *Egyptian Art in the Age of the Pyramids*, 1999.

---

## 8. Shared three.js asset (approved)

`three-r155-shared-asset.min.js` is the r155 UMD build to vendor once, e.g. as `assets/vendor/three-3d.min.js`. 645 KB raw, **160 KB gzipped**, cached once and shared by every 3D page. The r132 build the site currently vendors renders this viewer washed out, so it must not be used for 3D pages.

## 9. Khufu — first pass (in progress)

`khufu.html` + `app_khufu.js` — the same engine, second monument, two documented states:

- **A · كما بُني**: base ~230 × 230 m, height 146.5 m, Tura white limestone casing (al-Rafi'i for the figures, Selim Hassan for the casing).
- **B · ما بقي اليوم**: casing cut at ~137 m (Giza Governorate); the missing ~9.5 m drawn as a gold ghost, extended along the same slope rather than guessed.

The model's slope is computed from the two documented numbers (base and height), not taken from another source. Still to do before this ships: the interior (King's Chamber, Queen's Chamber, Grand Gallery, passages) as a section cut — and those need documented dimensions from a source before anything is modelled. No interior geometry has been invented.

A note for whoever picks this up: the boot camera angle must be set to its final value, not animated, when a `?stage=` deep link is used — otherwise a screenshot can catch the model mid-transition.
