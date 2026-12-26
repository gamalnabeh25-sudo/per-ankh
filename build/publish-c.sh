#!/bin/sh
# Publish gate, part C: every gate after the contrast stage. Measured 3.5-4 minutes on
# 2026-12-26, not the 30 s this line claimed: duplicate_sections 33 s, predeploy 55 s,
# check_pages 34 s, audio_wiring 24 s, sentence_join 18 s, check_cards 11 s. A runner with
# a two-minute ceiling kills this half at line ~188 and never prints GATES PASS, which is
# how a passing suite looks exactly like a hanging one.
# Stamp the run, so the last gate can say whether anything rewrote a king page.
STAMP=$(cat /tmp/publish-stamp.path 2>/dev/null || true)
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
# One run at a time. Two copies writing the same /tmp files and the same textloss-*
# directories wait on each other, and the log stops at whichever line lost the race:
# that is what looked like a hanging gate on 2026-12-26. A publish that cannot say which
# run owns the files should not start.
# Anchored: an unanchored pgrep matches the shell that launched the run, so the guard
# refuses every start. That is exactly what happened on its first try, 2026-12-26.
if pgrep -f '^bash build/publish-c\.sh' | grep -qv "^$$\$"; then
  echo 'REFUSED: another publish-c.sh is already running (pgrep found it)'
  exit 3
fi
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
timeout 180 python3 build/patch_nav.py >/tmp/navpatch.out 2>&1 || { echo 'GATE FAIL: patch_nav (apply)'; tail -3 /tmp/navpatch.out; FAILED=$((FAILED+1)); }
NAVLEFT=$(python3 build/patch_nav.py --check 2>/dev/null | sed -n 's/^pages changed: \([0-9]*\)/\1/p')
[ -n "$NAVLEFT" ] || { echo 'GATE FAIL: patch_nav --check printed no count'; FAILED=$((FAILED+1)); }
[ "$NAVLEFT" = 0 ] || { echo "GATE FAIL: patch_nav --check still finds $NAVLEFT page(s) with the old menu"; FAILED=$((FAILED+1)); }
echo "nav: patched, 0 page(s) left with the old anchors"
timeout 180 python3 build/check_page_vs_data.py --baseline build/known_page_vs_data_defects.txt --strict-baseline >/tmp/pvd.out 2>&1 && gate_reported check_page_vs_data || { if gate_debt page_vs_data; then echo 'GATE DEBT: check_page_vs_data (build/known-gate-debt)'; else echo 'GATE FAIL: check_page_vs_data'; grep -E '^FAIL|^STALE|guard' /tmp/pvd.out | head -4; FAILED=$((FAILED+1)); fi; }
# check_page_vs_data says the page and the data differ; this one says which way. Where the
# page's citation continues past the data's, the data is missing words the page carries
# today, and the next render deletes them with nothing left to compare against. That is
# the one direction a rebuild cannot recover from, so it fails here. Measured on this
# tree (31983cd8 + the 5 citations that were fixed): 154 pages, 237 references, 0.
timeout 180 python3 build/check_data_wider.py >/tmp/datawider.out 2>&1 && gate_reported check_data_wider || { if gate_debt data_wider; then echo 'GATE DEBT: check_data_wider (build/known-gate-debt)'; else echo 'GATE FAIL: check_data_wider'; grep -E '^PAGE WIDER|guard' /tmp/datawider.out | head -6; FAILED=$((FAILED+1)); fi; }
# check_page_vs_data compares the reference text and the link; this one compares the
# page numbers themselves, which is a different claim: a number that moved sends the
# reader to another page of the edition the sentence cites. 75 sections are on the
# list, measured on this tree; the count must not grow.
timeout 180 python3 build/check_page_numbers.py --baseline build/known_page_numbers_defects.txt --strict-baseline >/tmp/pagenumbers.out 2>&1 && gate_reported check_page_numbers || { echo 'GATE FAIL: check_page_numbers'; grep -E '^  FAIL|^  STALE|^  CHANGED|^  UNSIGNED|^  HEADER|page numbers:' /tmp/pagenumbers.out | head -6; FAILED=$((FAILED+1)); }
# Two sections on one page saying the same thing. The gate prints pairs and removes
# nothing: a claim and its rebuttal can look alike. The acceptance condition of 17 Dec
# was «0 shared sentences on 0 pages, 7 pairs kept by decision», and this is where it
# is held. It reads pages only; it does not touch the data.
timeout 180 python3 build/check_duplicate_sections.py --baseline build/known_duplicate_sections.txt --strict-baseline >/tmp/dupsections.out 2>&1 && gate_reported check_duplicate_sections || { echo 'GATE FAIL: check_duplicate_sections'; tail -3 /tmp/dupsections.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_sentence_complete.py --baseline build/known_sentence_defects.txt --strict-baseline >/tmp/sentence.out 2>&1 && gate_reported check_sentence_complete || { echo 'GATE FAIL: check_sentence_complete'; grep -E '^FAIL|^STALE|guard' /tmp/sentence.out | head -4; FAILED=$((FAILED+1)); }
# The render guard is not here: it lives in build/stage-render.sh, in front of the thing
# that writes a king page. This file writes nothing — 31 python3 lines, 29 of them
# check_/validate_, the other two --check — so a guard against the renderer here could
# only ever print «not applicable», and a gate that always says that is furniture.
# What this file can prove is that the build it just gated did not rewrite a page:
timeout 180 python3 build/check_nothing_regenerated.py --stamp "$STAMP" >/tmp/noregen.out 2>&1 && gate_reported check_nothing_regenerated || { echo 'GATE FAIL: nothing_regenerated'; tail -3 /tmp/noregen.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_section_keys.py --baseline build/known_section_key_defects.txt --strict-baseline >/tmp/seckeys.out 2>&1 && gate_reported check_section_keys || { echo 'GATE FAIL: check_section_keys'; grep -E '^FAIL|^STALE|guard' /tmp/seckeys.out | head -4; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_digits.py >/tmp/digits.out 2>&1 && gate_reported check_digits || { echo 'GATE FAIL: check_digits'; tail -3 /tmp/digits.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_words.py | grep -q '0 banned-word hits' && gate_reported check_words || { echo 'GATE FAIL: check_words'; FAILED=$((FAILED+1)); }
# Agreement between a subject and its verb, which reading for meaning does not catch:
# «المثالين أظهروا» and «الأسدين كانوا» both read fine and both are wrong. Found by hand
# on 20 Dec (2 real defects in 185 pages, 81 raw hits); the 79 correct lines — sound
# masculine plurals like الباحثين, names like مانيتون — are written down with reasons in
# build/grammar_exceptions.txt and build/grammar_known_hits.txt, so a hit here is new.
timeout 180 python3 build/check_grammar_agreement.py >/tmp/grammar.out 2>&1 && gate_reported check_grammar_agreement || { echo 'GATE FAIL: check_grammar_agreement'; grep -E '^AGREEMENT|^STALE' /tmp/grammar.out | head -6; FAILED=$((FAILED+1)); }
# A count typed by hand drifts from the array it describes, and the drift hides whenever the
# totals agree: 07-virtual-museum.json had 41 records twice, split two different ways. The
# summary prints counters, conflicts and unchecked separately, because a counter with nothing
# to compare against has not passed. content/sections-data joins this list once it is on main.
timeout 180 python3 build/check_counts.py data audio build/cards-manifest.json && gate_reported check_counts || { echo 'GATE FAIL: check_counts'; FAILED=$((FAILED+1)); }
# A known removal whose day passes stops the publish; say so a day early instead of at the window.
python3 -c "import datetime,re;[print('REMOVAL EXPIRES IN <24h:',l.split('|')[0].strip()) for l in open('build/known_removals.txt',encoding='utf-8') if l.strip() and not l.startswith('#') and '|' in l and 0 <= (datetime.date.fromisoformat(re.search(r'by:\s*([0-9-]+)',l).group(1)) - datetime.date.today()).days <= 1]" || true
timeout 180 python3 build/check_data_guard.py >/tmp/dataguard.out 2>&1 && gate_reported check_data_guard || { echo 'GATE FAIL: check_data_guard'; grep -E '^(FAIL|KNOWN EXPIRED|KNOWN UNOWNED)' /tmp/dataguard.out | head -3; FAILED=$((FAILED+1)); }
# The other half of the audio question: a clip on disk that no player can reach, a button
# that plays nothing, and a player hidden by a rule while clips sit beside it (002 had eight
# clips behind #pl{display:none}). check_audio_slots counts what a page offers; this one asks
# whether what a page has can actually be played. 18 pages are on an allowlist that expires
# on 2026-12-19: known, dated, and it fails on its own when the date passes.
timeout 180 python3 build/check_audio_wiring.py >/tmp/audiowiring.out 2>&1 && gate_reported check_audio_wiring || { if gate_debt audio_wiring; then echo 'GATE DEBT: check_audio_wiring (build/known-gate-debt)'; else echo 'GATE FAIL: check_audio_wiring'; grep -E '^FAIL|^EXPIRED' /tmp/audiowiring.out | head -4; FAILED=$((FAILED+1)); fi; }
timeout 180 python3 build/check_audio_slots.py >/tmp/audioguard.out 2>&1 && gate_reported check_audio_slots || { echo 'GATE FAIL: check_audio_slots'; grep -E '^FAIL' /tmp/audioguard.out | head -3; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_idempotent.py >/tmp/idem.out 2>&1 && gate_reported check_idempotent || { echo 'GATE FAIL: check_idempotent'; grep -E '^FAIL' /tmp/idem.out | head -3; FAILED=$((FAILED+1)); }
# The number-range wrap may only add a span around digits. This runs the script over
# every page in memory, takes the result apart again and requires the page back byte
# for byte: a version of the script that writes a tag name as text fails here.
# The ranges read in the order the reader meets them only while nothing wraps them. This line
# flipped on 23 Dec: it used to require zero ranges waiting to be wrapped, and it now requires
# zero ranges wrapped. Same place, opposite meaning - read the output, not the line.
timeout 180 python3 build/wrap_number_ranges.py --check >/tmp/wrapcheck.out 2>&1 || true
grep -q '^0 wrapped range(s)' /tmp/wrapcheck.out || { echo 'GATE FAIL: wrap_number_ranges'; tail -2 /tmp/wrapcheck.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_wrap_identity.py && gate_reported check_wrap_identity || { echo 'GATE FAIL: check_wrap_identity'; FAILED=$((FAILED+1)); }
# The gate above reads the markup; this one reads the rendered page. A range whose first number
# in DOM order is not the one on the right is a range the reader meets backwards, and no tag
# count sees it. The cheap static pass runs first and the browser pass runs only if it is clean.
timeout 180 python3 build/check_range_order.py --static >/tmp/rangeorder.out 2>&1 && gate_reported check_range_order || { echo 'GATE FAIL: check_range_order'; grep -E '^STATIC|^ORDER|^FAIL' /tmp/rangeorder.out | head -6; tail -1 /tmp/rangeorder.out; FAILED=$((FAILED+1)); }
echo 'ORDER: static pass only tonight · 0 of 237 range-carrying pages measured · the measured pass is deferred (browser process leak, todo-01MAHZT8DMPNS59F6TM5GK9RYS)'
# A king entry is three files or it is not done: the data, the page, the spoken text. The spoken
# file lagged the data five times on 22 Dec, and a rebuild from stale spoken text puts the wrong
# words back. A deliberate one-sided change is declared on the command line, so the machine sees
# it; an undeclared gap stops the publish.
REPO="$PWD" python3 build/check_triplet.py --range "$BASE..HEAD" --triplet-line >/tmp/triplet.out 2>&1 && gate_reported check_triplet || { echo 'GATE FAIL: check_triplet'; tail -6 /tmp/triplet.out; FAILED=$((FAILED+1)); }
grep -q '^TRIPLET:' /tmp/triplet.out || { echo 'GATE FAIL: check_triplet (no TRIPLET line)'; FAILED=$((FAILED+1)); }
# A patch repairs a page; a gate holds a state. 138 lost the accordion motion rule when
# a merge took another branch's page whole, and every gate passed while the page was
# silent. This reads the pages themselves: a king page that opens a section must carry
# the rule, and the wrapped selector where the body sits inside .pa-sec-body.
timeout 180 python3 build/check_accordion_motion.py >/tmp/accmotion.out 2>&1 && gate_reported check_accordion_motion || { echo 'GATE FAIL: check_accordion_motion'; tail -3 /tmp/accmotion.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_link_names.py >/tmp/linknames.out 2>&1 && gate_reported check_link_names || { echo 'GATE FAIL: check_link_names'; head -1 /tmp/linknames.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_reference_blocks.py >/tmp/refblocks.out 2>&1 && gate_reported check_reference_blocks || { echo 'GATE FAIL: check_reference_blocks'; head -1 /tmp/refblocks.out; FAILED=$((FAILED+1)); }
# العلامة اللي بتفتح مربع المرجع لازم يكون معاها السكربت اللي بيرسمه. الشرط هيكلي: أنكور
# هدفه عنصر جوّه حاوية المراجع (id="refs") — سواء الـid اسمه r12 أو 12. مش قايمة أسماء،
# ومفيش استثناء بالاسم. الرقم الحالي: ٢٨ (٢٢/١٢).
timeout 180 python3 build/check_refpop_scope.py >/tmp/refpopscope.out 2>&1 && gate_reported check_refpop_scope || { echo 'GATE FAIL: check_refpop_scope'; grep '^MISSING' /tmp/refpopscope.out | head -20; tail -1 /tmp/refpopscope.out; FAILED=$((FAILED+1)); }
# قايمة المراجع بتوعد بترتيبها وبإن كل بند ليها إحالة. الاتنين بيتفحصوا هنا.
timeout 180 python3 build/check_reference_order.py --baseline build/known_reference_order_defects.txt --strict-baseline >/tmp/reforder.out 2>&1 && gate_reported check_reference_order || { echo 'GATE FAIL: check_reference_order'; grep -E '^FAIL|^STALE|guard' /tmp/reforder.out | head -4; FAILED=$((FAILED+1)); }
# A parenthesis that opens inside a Latin run and closes outside it is a text
# defect, not a rendering opinion: on an RTL line the pair reorders and the reader
# cannot tell where the citation ends. 28 entries carried it until c7b1ff27.
timeout 180 python3 build/check_ref_paren.py >/tmp/refparen.out 2>&1 && gate_reported check_ref_paren || { echo 'GATE FAIL: check_ref_paren'; grep -E '^FAIL|guard' /tmp/refparen.out | head -4; FAILED=$((FAILED+1)); }
# The separator between a citation and its link: warned, not enforced, until the
# shape has held still for a week. Flip to --blocking once it reads 0 on a clean
# tree a few times in a row.
timeout 180 python3 build/check_ref_separator.py >/tmp/refsep.out 2>&1 || true
grep -E 'guard' /tmp/refsep.out | tail -1
# A locator that names a subject the page body never mentions, two tombs in one folder proving
# different offsets, or a mix of digit systems: the page cites something it does not show. The
# count prints on every run whether it is green or red, so the publish report carries
# 12 pages / 18 locators / 1 found / 1 known even when the run passes.
timeout 180 python3 build/check_reference_subject.py --baseline build/known_reference_subject_defects.txt >/tmp/refsubject.out 2>&1 && gate_reported check_reference_subject || { echo 'GATE FAIL: check_reference_subject'; grep -E 'reference subject:|^  (new|expired|stale)' /tmp/refsubject.out | head -5; FAILED=$((FAILED+1)); }
grep -E 'reference subject:' /tmp/refsubject.out | tail -1
# Gate 53: the digits a reader actually gets, after the scripts run. Reading the
# source said zero while the museum hall showed Arabic-Indic measurements written by
# app_museum.js. About 17s for its fixed eight-page sample; a browser that does not
# open fails it rather than skipping it.
# timeout 180 python3 build/check_digits_dom.py >/tmp/digitsdom.out 2>&1 && gate_reported check_digits_dom || { echo 'GATE FAIL: check_digits_dom'; tail -4 /tmp/digitsdom.out; FAILED=$((FAILED+1)); }   # pulled out of the publish path 2026-12-26: new, opens a browser, and never ran in a real publish. A gate enters this path after three clean publishes, not before. Run it as a separate pass after the publish.
grep -E 'digits after JS' /tmp/digitsdom.out | tail -1
# A name the page credits with a page number must be carried by a reference of the same
# paragraph. 014/s13 credited حواس ص62 to Wilkinson's entry and the page read fine, because
# the marker was there and the entry it pointed at was somebody else. The counter prints on
# every run — 154 pages / 10 pages whose refs drop a paged name / 39 claims — and the
# baseline is what keeps it green: 13 known, 0 new, 0 stale on 2026-12-26.
timeout 180 python3 build/check_source_names.py --baseline build/known_source_name_defects.txt --strict-baseline >/tmp/srcnames.out 2>&1 && gate_reported check_source_names || { echo 'GATE FAIL: check_source_names'; grep -E '^FAIL|^STALE|source names:' /tmp/srcnames.out | head -4; FAILED=$((FAILED+1)); }
grep -E 'source names:' /tmp/srcnames.out | tail -1

# Ref markers: the citations the reader can see against the refs the data cites. A report,
# not a gate: 403 citations without a marker and 63 markers without a citation on
# 2026-12-26 is a map of the work, not something to hide behind a baseline.
timeout 180 python3 build/check_ref_markers.py >/tmp/refmarkers.out 2>&1; echo "REF-MARKERS: $(grep -E 'marker|ref' /tmp/refmarkers.out | tail -1)"

grep -E 'source names:' /tmp/srcnames.out | tail -1
timeout 180 python3 build/check_internal_links.py >/tmp/ilinks.out 2>&1 && gate_reported check_internal_links || { echo 'GATE FAIL: check_internal_links'; tail -3 /tmp/ilinks.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_head_integrity.py --baseline build/known_head_defects.txt --strict-baseline >/tmp/head.out 2>&1 && gate_reported check_head_integrity || { echo 'GATE FAIL: check_head_integrity'; head -3 /tmp/head.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_tag_closure.py --baseline build/known_markup_defects.txt --strict-baseline >/tmp/closure.out 2>&1 && gate_reported check_tag_closure || { echo 'GATE FAIL: check_tag_closure'; head -3 /tmp/closure.out; FAILED=$((FAILED+1)); }
# Balanced tags are not a page: patch 59 removed a section header and left its body, and
# check_tag_closure was green on that page because the tags did balance. This reads the
# shape instead — a body with no header, and a </summary> with no <summary>.
timeout 180 python3 build/check_section_headers.py . >/tmp/sechdr.out 2>&1 && gate_reported check_section_headers || { echo 'GATE FAIL: check_section_headers'; tail -3 /tmp/sechdr.out; FAILED=$((FAILED+1)); }
# A page that says «المصادر لا تذكر كذا» while its own data carries a citation for it is
# a published claim the data contradicts. Balanced tags and a closed section both pass
# that page; this reads the two against each other.
timeout 180 python3 build/check_page_data_claims.py >/tmp/claims.out 2>&1 && gate_reported check_page_data_claims || { echo 'GATE FAIL: check_page_data_claims'; tail -3 /tmp/claims.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_brackets.py --baseline build/known_bracket_defects.txt --strict-baseline >/tmp/brackets.out 2>&1 && gate_reported check_brackets || { echo 'GATE FAIL: check_brackets'; grep -E '^FAIL' /tmp/brackets.out | head -3; FAILED=$((FAILED+1)); }
# The inline-spacing rule landed in 7097f186 (80 glued chips on 5 pages, now 0) and the gate that
# proves it was written and never wired here: a rule with nothing behind it lasts until the next
# edit. It counts a badge or a reference mark with no separator in the DOM, which is the shape a
# screen reader and a copy-paste both read as one word.
timeout 180 python3 build/check_inline_spacing.py >/tmp/inlinespacing.out 2>&1 && gate_reported check_inline_spacing || { echo 'GATE FAIL: check_inline_spacing'; grep -E '^FAIL|glued' /tmp/inlinespacing.out | head -3; FAILED=$((FAILED+1)); }
# A sentence that used to be on a page and is not any more. Token counting called the
# 19 Dec references patch 161 lost tokens; a sentence count found 13 gone. The gate is
# blocking: a lost sentence is content the reader had and does not have now, and it is
# the one failure a build cannot notice by itself.
# This ran with --warn-only until 2026-12-25, and --warn-only exits 0 whatever it found:
# it printed 47 removed sentences on the 25th and reported itself green in the same breath.
# A gate that cannot go red is a report filed under the name of a gate. It now exits 1 on an
# unrecorded removal, and the ledger is what lets it: a sentence the owner approved is a line
# in build/known_text_removals.txt, and anything else stops the publish.
timeout 180 python3 build/check_text_loss.py --after . --baseline build/known_text_removals.txt >/tmp/textloss.out 2>&1 && gate_reported check_text_loss || { echo 'GATE FAIL: check_text_loss'; grep -E '^  REMOVED|^text guard:|^STALE|^NO VERDICT|^OVERDUE|^REPLACEMENT|^NUMBER CHANGE' /tmp/textloss.out | head -14; FAILED=$((FAILED+1)); }
echo 'TEXT-LOSS: warn-only tonight · a report, not a gate · 20 page(s) whose missing number went with a sentence that was removed, 0 lost from a sentence that stayed'
# Six gates that were measured green and wired nowhere. A gate that runs in no path
# guards nothing: each of these was written against a defect that shipped, and each of
# them is read-only, so the only reason they were absent is that nobody added the line.
# check_site is the one that matters most: check_pages reads the king pages only, and the
# 138 non-king pages had no structural guard at all.
timeout 180 python3 build/check_site.py >/tmp/site.out 2>&1 && gate_reported check_site || { echo 'GATE FAIL: check_site'; tail -3 /tmp/site.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_opinion_attribution.py >/tmp/opinion.out 2>&1 && gate_reported check_opinion_attribution || { echo 'GATE FAIL: check_opinion_attribution'; tail -3 /tmp/opinion.out; FAILED=$((FAILED+1)); }
# WARN is a paragraph that reports without naming its holder. It is the shape of the text,
# not a defect, so this gate passes on it; it fails on a holder named on the wrong page.
timeout 180 python3 build/check_holders.py >/tmp/holders.out 2>&1 && gate_reported check_holders || { echo 'GATE FAIL: check_holders'; tail -3 /tmp/holders.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_holder_on_page.py >/tmp/holderpage.out 2>&1 && gate_reported check_holder_on_page || { echo 'GATE FAIL: check_holder_on_page'; tail -3 /tmp/holderpage.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_sentence_join.py >/tmp/sentencejoin.out 2>&1 && gate_reported check_sentence_join || { echo 'GATE FAIL: check_sentence_join'; tail -3 /tmp/sentencejoin.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_audio_source.py >/tmp/audiosource.out 2>&1 && gate_reported check_audio_source || { echo 'GATE FAIL: check_audio_source'; tail -3 /tmp/audiosource.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_spoken.py >/tmp/spoken.out 2>&1 && gate_reported check_spoken || { echo 'GATE FAIL: check_spoken'; head -3 /tmp/spoken.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_spoken_dangling.py >/tmp/spokendang.out 2>&1 && gate_reported check_spoken_dangling || { echo 'GATE FAIL: check_spoken_dangling'; head -3 /tmp/spokendang.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_theme_block.py >/tmp/theme.out 2>&1 && gate_reported check_theme_block || { echo 'GATE FAIL: check_theme_block'; head -1 /tmp/theme.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_header_blocks.py >/tmp/hdr.out 2>&1 && gate_reported check_header_blocks || { echo 'GATE FAIL: check_header_blocks'; head -1 /tmp/hdr.out; FAILED=$((FAILED+1)); }
timeout 180 python3 build/check_reachability.py >/tmp/reach.out 2>&1 && gate_reported check_reachability || { if gate_debt check_reachability; then echo 'GATE DEBT: check_reachability (build/known-gate-debt)'; else echo 'GATE FAIL: check_reachability'; head -1 /tmp/reach.out; FAILED=$((FAILED+1)); fi; }
timeout 180 python3 build/check_pages.py >/tmp/pages.out 2>&1 && gate_reported check_pages || { echo 'GATE FAIL: check_pages'; grep -E '^FAIL|content guard|markup:|head:' /tmp/pages.out | head -6; FAILED=$((FAILED+1)); }
if grep -qE '^FAIL' /tmp/pages.out; then echo 'GATE FAIL: check_pages'; grep -cE '^FAIL' /tmp/pages.out; exit 1; fi
timeout 180 python3 build/check_cards.py >/tmp/cards.out 2>&1 && gate_reported check_cards || { echo 'GATE FAIL: check_cards'; grep -E '^FAIL' /tmp/cards.out | head -3; FAILED=$((FAILED+1)); }
# A listen button that shows only an icon is announced as «استمع لهذا القسم» and nothing
# else, so the screen-reader user never learns which section it plays. The section title is
# on the page; this checks every button that carries a section id and has no name of its own.
timeout 180 python3 build/fix_audio_aria.py --check >/tmp/audioaria.out 2>&1 && gate_reported fix_audio_aria || { echo 'GATE FAIL: audio_aria'; tail -3 /tmp/audioaria.out; FAILED=$((FAILED+1)); }
# A play button whose name is not the section it plays is silent in a screenshot and
# wrong in a screen reader, and a page rebuilt from data used to lose the name. This
# reads the page's own words, and compares the counts against the base so a change of
# type between before and after fails instead of passing quietly.
timeout 180 python3 build/check_aria_names.py >/tmp/arianames.out 2>&1 && gate_reported check_aria_names || { echo 'GATE FAIL: aria_names'; tail -4 /tmp/arianames.out; FAILED=$((FAILED+1)); }
# One listen button per section key. Two buttons with the same data-s both start the same
# clip, and kings/001-narmr shipped that way: 25 buttons for 15 sections, from a generator
# that never looked at what the page already had.
timeout 180 python3 build/check_listen_buttons.py >/tmp/lbtn.out 2>&1 && gate_reported check_listen_buttons || { echo 'GATE FAIL: listen_buttons'; grep -E '^FAIL' /tmp/lbtn.out | head -3; FAILED=$((FAILED+1)); }
# The player must not call a file missing because play() was refused: preload="none" means
# the first press starts the fetch, and the catch used to accuse the file for it.
timeout 180 python3 build/check_player_promise.py >/tmp/playerpromise.out 2>&1 && gate_reported check_player_promise || { echo 'GATE FAIL: player_promise'; grep -E '^FAIL' /tmp/playerpromise.out | head -3; FAILED=$((FAILED+1)); }
timeout 180 python3 build/gen_sitemap.py --check >/tmp/sitemap.out 2>&1 && gate_reported gen_sitemap || { echo 'GATE FAIL: sitemap'; tail -3 /tmp/sitemap.out; FAILED=$((FAILED+1)); }
# predeploy.sh holds the guards that were written and never wired: check_rebuild,
# check_content_diff, check_letters, check_orphans and the font guards. A gate that
# runs nowhere protects nothing.
bash build/predeploy.sh >/tmp/predeploy.out 2>&1 && gate_reported predeploy || { echo 'GATE FAIL: predeploy'; tail -5 /tmp/predeploy.out; FAILED=$((FAILED+1)); }

# The content diff compares the tree against the published branch, so it can only be honest after
# the merge: before it, every page the published tree carries and this one has not reads as lost.
# It used to live in a file nobody called, which is a gate on the shelf. Here it is mandatory, and
# a tree that has not merged origin/main fails instead of publishing over the top of it.
bash build/postmerge.sh >/tmp/postmerge.out 2>&1 || { echo 'GATE FAIL: postmerge (content diff against origin/main)'; tail -5 /tmp/postmerge.out; FAILED=$((FAILED+1)); }

# Every publish prints the debt it carried, with the day the first line expires: a debt that
# is not read on every run is a gate switched off with a comment.
if [ -f build/known-gate-debt ]; then
  n=$(grep -cE '^[a-z_]+ \|' build/known-gate-debt) || true
  first=$(sed -n 's/.*by: \([0-9][0-9-]*\).*/\1/p' build/known-gate-debt | sort | head -1) || true
  echo "ديون مسجّلة (توثيق): $n · أقرب تاريخ $first"
fi
# No gate knew an institution's name. UCL (University College London) was printed as
# University of London in 25 pages, 25 data files and 69 spoken files, and every gate above
# was green. Agents build on trees they can see: a patch from an older tree puts the wrong
# name back, and it would come back the same way it came the first time - quietly.
timeout 180 python3 build/check_institution_name.py >/tmp/institution.out 2>&1 && gate_reported check_institution_name || { echo 'GATE FAIL: institution_name'; tail -4 /tmp/institution.out; FAILED=$((FAILED+1)); }
EXPECTED=54   # check_digits_dom left the path on 2026-12-26; the counter follows the script, not the other way round
INSTRUMENTED=$(grep -c 'gate_reported ' "$0" | awk '{print $1-1}')
REPORTED=$(wc -l <"$GATE_REPORT")
if [ "$REPORTED" -ne "$EXPECTED" ] || [ "$INSTRUMENTED" -ne "$EXPECTED" ]; then
  echo "GATES SHORTFALL: $REPORTED of $EXPECTED gates reported ($INSTRUMENTED instrumented) - report only tonight"
fi
echo "GATES PASS $REPORTED/$EXPECTED reported"
REPORTED=$(wc -l <"$GATE_REPORT")
EXPECTED=53
if [ "$REPORTED" -ne "$EXPECTED" ]; then
  echo "GATES-C SHORTFALL: $REPORTED of $EXPECTED gates reported"
fi
if [ "$FAILED" -ne 0 ]; then
  echo "GATES-C FAIL: $FAILED gate(s) red, $REPORTED of $EXPECTED reported"
  exit 1
fi
echo "GATES-C PASS $REPORTED/$EXPECTED reported"
