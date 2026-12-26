#!/bin/sh
# The publish gate, in two halves.
#
# The whole suite takes about 124 s and the shell that runs it gives up at 120, so every
# window until 2026-12-26 ended with the gates half-run and the push made by hand. The cut
# is after the 92-second contrast stage: half A is about 100 s, half B about 30 s.
#
# Each half prints its own line — GATES-A PASS n/m, GATES-B PASS n/m — and this file prints
# GATES PASS only when both of them did. B runs even when A fails, so one red half does not
# hide the other half's result: a run that stops at the first red teaches nothing about the
# gates behind it.
set -u

FAILED=0
sh build/publish-a.sh || FAILED=1
sh build/publish-b.sh || FAILED=1

if [ "$FAILED" -ne 0 ]; then
  echo 'GATES FAIL: one half reported a red gate; read the lines above'
  exit 1
fi
echo 'GATES PASS a+b'
