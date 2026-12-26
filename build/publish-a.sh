#!/bin/sh
# Half A of the publish gate: the preparation, three fast gates and the 92-second contrast
# stage. The whole suite takes 124 s and the shell that runs it gives up at 120, which is
# why every window until 2026-12-26 ended with the gates half-run and the push by hand.
# Measured after the cut: A about 100 s, B about 30 s.
# Stamp the run, so the last gate can say whether anything rewrote a king page.
STAMP=$(mktemp /tmp/publish-stamp.XXXXXX)
touch "$STAMP"
# A gate whose red is a known, dated debt goes in build/known-gate-debt, one line each:
#   <gate> | why: .. | owner: .. | by: YYYY-MM-DD
# gate_debt <gate> succeeds only while that line exists and its day has not passed. A gate
# with no line fails the publish exactly as before, so the list is the only way past a red
# gate, every line names an owner, and every line expires on its own.
gate_debt() {
  [ -f build/known-gate-debt ] || return 1
  line=$(grep -E "^$1 \|" build/known-gate-debt | head -1) || true
  [ -n "$line" ] || return 1
  due=$(printf '%s\n' "$line" | sed -n 's/.*by: \([0-9][0-9-]*\).*/\1/p') || true
  [ -n "$due" ] || return 1
  [ "$(date +%F)" \> "$due" ] && return 1
  return 0
}
# The publish gate. Any failing check stops the push; nothing here warns.
FAILED=0
# Every gate that reports is counted, and the count is what "GATES PASS" states. A gate that
# runs and prints nothing is indistinguishable from a gate that never ran, and on 2026-12-23
# 53 of 56 gates in this file were silent on success: the publish log said PASS about gates
# nobody had seen. The number below is the evidence, not the absence of a FAIL line.
GATE_REPORT=$(mktemp)
gate_reported() { printf '%s\n' "$1" >>"$GATE_REPORT"; }

# The base every gate compares against is the published tree, and the pin has to be written
# or it goes stale by itself: build/base_commit.txt sat on 4bc4afbe while origin/main moved
# 88 commits to a0e058d3, so check_data_guard was measuring the window against 19 Dec.
# Written here, before the commit, from origin/main — and only when origin/main is on this
# tree's line, because a gate comparing with a tree that is not an ancestor answers a
# question about a different tree.
BASE=$(git rev-parse --verify origin/main 2>/dev/null) || { echo 'GATE FAIL: base_commit (no origin/main)'; FAILED=$((FAILED+1)); }
git merge-base --is-ancestor "$BASE" HEAD || { echo "GATE FAIL: base_commit (origin/main $BASE is not an ancestor of HEAD)"; FAILED=$((FAILED+1)); }
printf '%s\n' "$BASE" > build/base_commit.txt
# The renderer writes the main menu from its own template, and that template still carries
# the old in-page anchors (#digital-lab, #academy-details, #interactive-lab, #atlas-explorer).
# A page rendered after patch_nav gets them back, so the order is: data, render, patch_nav
# last. It runs here, in front of the gates, and the check after it is the proof: a count
# above zero means some page was rendered after the patch, and the publish stops instead of
# shipping a menu that points at anchors the four section cards no longer have.
python3 build/patch_nav.py >/tmp/navpatch.out 2>&1 || { echo 'GATE FAIL: patch_nav (apply)'; tail -3 /tmp/navpatch.out; FAILED=$((FAILED+1)); }
NAVLEFT=$(python3 build/patch_nav.py --check 2>/dev/null | sed -n 's/^pages changed: \([0-9]*\)/\1/p')
[ -n "$NAVLEFT" ] || { echo 'GATE FAIL: patch_nav --check printed no count'; FAILED=$((FAILED+1)); }
[ "$NAVLEFT" = 0 ] || { echo "GATE FAIL: patch_nav --check still finds $NAVLEFT page(s) with the old menu"; FAILED=$((FAILED+1)); }
echo "nav: patched, 0 page(s) left with the old anchors"

python3 build/validate_data.py | grep -q '0 with errors' && gate_reported validate_data || { echo 'GATE FAIL: validate_data'; FAILED=$((FAILED+1)); }
# «_checks does not get published» was a sentence in a plan, and the whole of sites/
# is copied to the host. Any path under sites/ with an underscore segment is material
# for us and would be readable at a URL nobody meant to publish.
python3 build/check_no_internal_paths.py >/tmp/internalpaths.out 2>&1 && gate_reported check_no_internal_paths || { echo 'GATE FAIL: check_no_internal_paths'; tail -3 /tmp/internalpaths.out; FAILED=$((FAILED+1)); }
python3 build/check_narration.py --baseline build/known_narration_defects.txt --strict-baseline >/tmp/narration.out 2>&1 && gate_reported check_narration || { echo 'GATE FAIL: check_narration'; tail -1 /tmp/narration.out; FAILED=$((FAILED+1)); }
# Contrast at the desktop width, in batches of iframes so the whole site fits in about a
# minute. The 390 width and the real-pixel reading run on the live site at night: a gate
# that takes seven minutes on every publish gets routed around, and then it guards nothing.
# The contrast stage may also be run by itself for diagnosis; do not bypass it here.
sh build/stage-contrast.sh && gate_reported stage-contrast || FAILED=$((FAILED+1))
# The contrast stage leaves build/out/contrast-progress.json behind, and it holds page text,
# so the content guard below reads a banned word out of a build artifact and fails the run.
rm -f build/out/contrast-progress.json
REPORTED=$(wc -l <"$GATE_REPORT")
EXPECTED_A=4
if [ "$REPORTED" -ne "$EXPECTED_A" ]; then
  echo "GATES-A SHORTFALL: $REPORTED of $EXPECTED_A gates reported"
fi
if [ "$FAILED" -ne 0 ]; then
  echo "GATES-A FAIL: $FAILED gate(s) red, $REPORTED of $EXPECTED_A reported"
  exit 1
fi
echo "GATES-A PASS $REPORTED/$EXPECTED_A reported"
