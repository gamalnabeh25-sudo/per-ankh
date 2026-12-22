#!/bin/sh
# The five read-only checks on hand-written pages, in one command.
#
# Nothing here writes to the tree: every step opens files, prints findings and exits.
# The header says what ran and what each step measured, so a silent step is visible.
#
#   sh build/check_pages_readonly.sh            # the whole site
#   sh build/check_pages_readonly.sh kings/014-zwsr
#
# Exit 0 only when every step is green. A step that fails to run is a failure, not a pass.
cd "$(dirname "$0")/.." || exit 2
target="$1"
if [ -z "$target" ]; then set --; fi

echo "check_pages_readonly — read-only, writes nothing"
echo "  runs: page numbers · duplicate text · source names · section keys · reference form"
echo

fail=0
run() {
  name="$1"; shift
  echo "== $name"
  if python3 "$@"; then
    echo "   PASS $name"
  else
    rc=$?
    echo "   FAIL $name (rc=$rc)"
    fail=1
  fi
  echo
}

run "page numbers vs data"      build/check_page_numbers.py
if [ -n "$target" ]; then run "duplicate text" build/check_duplicate_text.py "$target"; else run "duplicate text" build/check_duplicate_text.py; fi
if [ -n "$target" ]; then run "source names" build/check_source_names.py "$target"; else run "source names" build/check_source_names.py; fi
run "section keys"              build/check_section_keys.py
run "reference form: parens"    build/check_ref_paren.py
run "reference form: brackets"  build/check_brackets.py

if [ "$fail" = "0" ]; then
  echo "check_pages_readonly: ALL PASS"
else
  echo "check_pages_readonly: FAIL — see the steps above"
fi
exit $fail
