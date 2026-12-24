#!/bin/sh
# The only way a patch reaches the tree. Applying one by hand is banned:
# a patch that passes `git apply --check` can still put a second <head> into a page,
# and a patch cut on an older tip can land on the wrong tree without saying so.
#
#   sh build/apply_patch.sh <patch> [<patch> ...]
#
# Three steps per patch, in order, each one a stop:
#   1. build/check_patch_shape.py - refuse a document shell added to a file the patch only edits.
#   2. base-sha - the patch names the commit it was cut on; HEAD must be that commit.
#   3. git apply, then the file count the patch claimed against the files it changed.
set -e

[ $# -gt 0 ] || { echo "usage: sh build/apply_patch.sh <patch> [<patch> ...]"; exit 2; }

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

for P in "$@"; do
  echo "== $P"
  [ -f "$P" ] || { echo "STOP: no such patch: $P"; exit 1; }

  # 1. shape
  python3 build/check_patch_shape.py "$P" || { echo "STOP: shape check refused $P"; exit 1; }

  # 2. base-sha
  WANT=$(sed -n 's/^base-sha:[[:space:]]*\([0-9a-f]\{7,40\}\).*/\1/p' "$P" | head -1)
  [ -n "$WANT" ] || { echo "STOP: $P has no base-sha: line. A patch with no base is a patch nobody can place."; exit 1; }
  HAVE=$(git rev-parse HEAD)
  case "$HAVE" in
    "$WANT"*) ;;
    *) echo "STOP: $P was cut on $WANT, HEAD is $HAVE. Re-cut it on the tip."; exit 1 ;;
  esac

  # 3. apply, then compare the file count the patch claims with what changed
  CLAIMED=$(grep -c '^+++ ' "$P" || true)
  git apply --check "$P" || { echo "STOP: git apply --check failed for $P"; exit 1; }
  git apply "$P"
  CHANGED=$(git diff --name-only | wc -l | tr -d ' ')
  echo "   applied: $CLAIMED file(s) claimed, $CHANGED changed"
  [ "$CLAIMED" = "$CHANGED" ] || { echo "STOP: $P claimed $CLAIMED file(s), $CHANGED changed. Look before committing."; exit 1; }
  git diff --stat | tail -1
done
