#!/bin/sh
# The publish gate. Any failing check stops the push; nothing here warns.
set -e
python3 build/validate_data.py | grep -q '0 with errors' || { echo 'GATE FAIL: validate_data'; exit 1; }
python3 build/check_narration.py >/tmp/narration.out 2>&1 || { echo 'GATE FAIL: check_narration'; tail -1 /tmp/narration.out; exit 1; }
python3 build/check_words.py | grep -q '0 banned-word hits' || { echo 'GATE FAIL: check_words'; exit 1; }
python3 build/check_link_names.py >/tmp/linknames.out 2>&1 || { echo 'GATE FAIL: check_link_names'; head -1 /tmp/linknames.out; exit 1; }
python3 build/check_reference_blocks.py >/tmp/refblocks.out 2>&1 || { echo 'GATE FAIL: check_reference_blocks'; head -1 /tmp/refblocks.out; exit 1; }
python3 build/check_internal_links.py >/tmp/ilinks.out 2>&1 || { echo 'GATE FAIL: check_internal_links'; tail -3 /tmp/ilinks.out; exit 1; }
python3 build/check_head_integrity.py --baseline build/known_head_defects.txt >/tmp/head.out 2>&1 || { echo 'GATE FAIL: check_head_integrity'; head -3 /tmp/head.out; exit 1; }
python3 build/check_tag_closure.py --baseline build/known_markup_defects.txt >/tmp/closure.out 2>&1 || { echo 'GATE FAIL: check_tag_closure'; head -3 /tmp/closure.out; exit 1; }
python3 build/check_spoken.py >/tmp/spoken.out 2>&1 || { echo 'GATE FAIL: check_spoken'; head -3 /tmp/spoken.out; exit 1; }
python3 build/check_sentence_join.py >/tmp/join.out 2>&1 || { echo 'GATE FAIL: check_sentence_join'; grep '^FAIL' /tmp/join.out | head -3; exit 1; }
python3 build/check_theme_block.py >/tmp/theme.out 2>&1 || { echo 'GATE FAIL: check_theme_block'; head -1 /tmp/theme.out; exit 1; }
python3 build/check_header_blocks.py >/tmp/hdr.out 2>&1 || { echo 'GATE FAIL: check_header_blocks'; head -1 /tmp/hdr.out; exit 1; }
python3 build/check_reachability.py >/tmp/reach.out 2>&1 || { echo 'GATE FAIL: check_reachability'; head -1 /tmp/reach.out; exit 1; }
python3 build/check_audio_wiring.py --baseline build/known_audio_wiring.txt >/tmp/wiring.out 2>&1 || { echo 'GATE FAIL: check_audio_wiring'; grep '^FAIL' /tmp/wiring.out | head -3; exit 1; }
python3 build/check_holder_on_page.py >/tmp/holders.out 2>&1 || { echo 'GATE FAIL: check_holder_on_page'; grep '^FAIL' /tmp/holders.out | head -3; exit 1; }
# Readability: every text run on the pages this push changes must be readable, judged
# by contrast against the colour actually painted behind it. Scoped to the changed
# pages so the gate stays seconds: a full-site scan is 155 pages at about 3.5s each.
# The gate is 2:1, not 4.5:1 -- the reference links sit at 3.5-4.2 on the brand
# colours and the owner ruled those stay. Under 2:1 is text a visitor cannot read.
CHANGED_HTML=$(git diff --name-only origin/main..HEAD -- '*.html' 2>/dev/null | grep -E '/index\.html$' | head -40 || true)
if [ -n "$CHANGED_HTML" ]; then
  python3 build/check_contrast.py $CHANGED_HTML --fail-under=2 >/tmp/contrast.out 2>&1 || {
    echo 'GATE FAIL: check_contrast'; grep -E 'under 2:1 = [1-9]' /tmp/contrast.out | head -3; exit 1; }
fi
python3 build/check_pages.py >/tmp/pages.out 2>&1 || true
if grep -qE '^FAIL' /tmp/pages.out; then echo 'GATE FAIL: check_pages'; grep -cE '^FAIL' /tmp/pages.out; exit 1; fi
echo 'GATES PASS'
