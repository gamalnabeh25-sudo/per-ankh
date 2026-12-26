#!/bin/sh
# The publish gate, in three parts.
#
# The whole suite takes about 124 s and the shell that runs it gives up at 120, so every
# window until 2026-12-26 ended with the gates half-run and the push made by hand. The owner's
# rule: any part that goes past 90 s is cut, not stretched. So:
#   A  the preparation and the three fast gates         ~3 s
#   B  the contrast stage, alone                        ~92 s
#   C  every gate after it                              ~30 s
#
# Each part prints its own line — GATES-A/B/C PASS n/m — and this file prints GATES PASS only
# when all three did. The later parts run even when an earlier one is red: a red gate must not
# hide the gates behind it, which is how three of them stayed invisible for a day.
set -u

FAILED=0
sh build/publish-a.sh || FAILED=1
sh build/publish-b.sh || FAILED=1
sh build/publish-c.sh || FAILED=1

if [ "$FAILED" -ne 0 ]; then
  echo 'GATES FAIL: one part reported a red gate; read the lines above'
  exit 1
fi
echo 'GATES PASS a+b+c'
