# Section content data — contract for the build agent

Files here are content only. Layout, styling and imagery treatment belong to the design agent; these files say what is written on the page, not how it looks.

## Files

- `05-architecture-art.json` — قسم «العمارة والفنون» (route `/architecture/`).

## Shape

```json
{
  "schema": "per-ankh.section/1",
  "section": {"id": "05", "slug": "architecture", "route": "/architecture/", "title": "...", "summary": "...", "intro": "..."},
  "evidence_badges": {"v": "موثّق", "d": "محل خلاف", "u": "لم يُتحقق منه"},
  "sections": [ ... ],
  "references": [{"id": "r1", "text": "...", "url": "..."}],
  "counts": {"sections": 12, "blocks": 146, "words": 4933}
}
```

## Section object

- `n` — order on the page. `id` — stable anchor (`a1`, `a2`, …), matches the live page's `<details id>`.
- `title` — Arabic section title.
- `image` — image slot the section needs: `slot_id`, `subject`, `orientation`, `notes`. Subject only; the treatment comes from the art-direction spec.
- `blocks` — ordered list. Render in order.
- `narration` — `{text, tashkeel: "pending"}`. `text` is exactly the written section text in reading order (paragraphs, opinion holders, disagreements, list items, stats), so the mp3 can be generated from it. Full tashkeel is applied at recording, not in this file.

## Block types

| type | fields | notes |
|---|---|---|
| `heading` | `text` | subheading inside a section |
| `paragraph` | `text`, `evidence`, `cites`, `pages` | main body |
| `opinion` | `holder`, `text`, `evidence`, `cites` | a named scholar's view, must show the holder |
| `disagreement` | `question`, `views[{holder, claim}]`, `evidence`, `cites` | render all views, never pick one |
| `list` | `title`, `items[]`, `evidence`, `cites` | e.g. the eight carving stages |
| `stat` | `label`, `value`, `note`, `evidence`, `cites` | figures worth a stat row |

`evidence` codes: `v` = موثّق, `d` = محل خلاف, `u` = لم يُتحقق منه. Render as the existing badge chip.

`cites` are `{"ref": "rN"}` pointing into `references`; the live page's numbered markers `[n]` and the bottom-sheet popup are built from them. `pages` carries the printed page range per volume (`{"volume": "ج2", "pages": "216"}`) and is already written inside the text as `(ج2 ص216)` where the source gives one — do not duplicate it in the UI.

## Provenance rules used here

- Egyptian scholars and the Ministry of Tourism and Antiquities first; foreign views only under the holder's name (e.g. Maspero in §6).
- Every page number is the printed page of the Hindawi 2019 edition of Selim Hassan, vol. 2 (ch. 9 «الفن», pp. 211–270). The volume-1 citations carried over from the live page are marked as they were; they were not re-read in this pass.
- Where Selim Hassan's reading is his own inference, the text says so and the badge is `d` or the sentence is flagged in place.
- No Wikipedia anywhere.
- Spelling of names follows the source text (ودمو، حم كا، نترخت، أبو صري).
