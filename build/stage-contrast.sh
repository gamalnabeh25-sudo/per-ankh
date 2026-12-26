#!/bin/sh
# Stage: contrast at the desktop width. It is the slowest gate (about 85 seconds on its
# own), and the whole publish took about 150 seconds — longer than a single command is
# allowed to run, which means the publish was never actually run end to end. Splitting
# at the slowest seam keeps every gate, and lets each half be run and read.
set -e
cd "$(dirname "$0")/.."
mkdir -p build/out
python3 build/check_contrast.py --all --widths=1440x900 --batch=24 \
  --baseline build/known_contrast_defects.txt --strict-baseline >build/out/contrast.log 2>&1 \
  || { echo 'GATE FAIL: check_contrast'; # A new entry is printed indented under its page ('    FAIL page width <tag class> ratio ink'),
# so a grep anchored at ^FAIL never showed it: the gate said '4 new' and named none of them.
grep -E '^ *(FAIL|STALE)|contrast guard' build/out/contrast.log | head -12; exit 1; }
grep -E 'contrast guard' build/out/contrast.log | tail -1
