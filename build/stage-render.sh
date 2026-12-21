#!/bin/sh
# The only way a king page is written from its data.
#
# The renderer rebuilds a page from data/kings/<slug>.json and does not reproduce the quiz
# block, which is written by build/quiz_build.py and is not a <details> section. So a
# rebuild deletes it. Measured on 2026-12-18: 24 pages carry a quiz and the renderer keeps
# it on none of them.
#
#   sh build/stage-render.sh kings/003-gr kings/004-gt
#
# Each page is rendered into a copy and compared to the page in the tree, quiz included,
# before anything is written. Any difference stops the run. Then the page is written and the
# count is printed, so the build can say how many pages it produced.
set -e
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || { echo 'stage-render: give at least one page, e.g. kings/003-gr'; exit 2; }

LIST=$(mktemp /tmp/stage-render-list.XXXXXX)
for p in "$@"; do
  slug=$(basename "$p")
  [ -f "kings/$slug/index.html" ] || { echo "stage-render: no page at kings/$slug/index.html"; exit 2; }
  echo "$slug" >> "$LIST"
done

echo "stage-render: comparing $(wc -l < "$LIST" | tr -d ' ') page(s) before writing any"
if ! python3 build/check_render_matches_live.py --regenerated "$LIST" \
      --baseline build/known_render_defects.txt >/tmp/stage-render-guard.out 2>&1; then
  echo 'stage-render: REFUSED — the renderer does not reproduce the page it would replace'
  grep -E '^FAIL|^REFUSED|render guard:' /tmp/stage-render-guard.out | head -8
  exit 1
fi
grep 'render guard:' /tmp/stage-render-guard.out | head -2

for slug in $(cat "$LIST"); do
  python3 build/render_king.py "$slug" || { echo "stage-render: render failed for $slug"; exit 1; }
  # The renderer writes the article and never the quiz: it has no mention of the word. A
  # page written by render_king alone comes out without its quiz block, and the guard above
  # cannot see that because it injects the quiz into its own copy. So the writer runs here,
  # right after the renderer, and a refusal stops the run instead of shipping a page with a
  # section missing. Pages with no quiz data are left alone.
  if [ -f "data/quiz/kings/$slug.json" ]; then
    python3 build/quiz_build.py "kings/$slug" || { echo "stage-render: quiz_build refused for $slug"; exit 1; }
  fi
  # Every word the page carried before the render has to be there after it, and the gate
  # names the section a word went missing from. Paragraph counts did not catch 001 losing
  # a sentence of its references or 030 losing page numbers in three sections.
  python3 build/check_render_text.py "$slug" || { echo "stage-render: text loss in $slug"; exit 1; }
done
echo "stage-render: regenerated: $(wc -l < "$LIST" | tr -d ' ') page(s)"

# What the regenerated pages say against the published tree. A report, not a gate:
# the renderer is being repaired, and this is the measurement of the repair.
python3 build/check_text_loss.py --after . --baseline build/known_text_removals.txt --warn-only \
  >/tmp/stage-render-text.out 2>&1 || true
grep -E '^  REMOVED|^text guard:' /tmp/stage-render-text.out | head -8
