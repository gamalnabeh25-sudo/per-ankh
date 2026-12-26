#!/usr/bin/env bash
# Push main only inside a publish window, and only what the gates approved.
#
# Every push to main is a production deployment on Vercel, and the free plan's
# daily deployment allowance ran out on 2026-12-13 because agents pushed patches
# all day: each commit was a deploy nobody asked for. From then on main moves
# twice a day, at midnight and at noon, Cairo time, and only from this script.
#
#   bash build/push.sh /path/to/token-file
#
# The token file is written by the vault (write-file) and deleted right after the
# push. Nothing here retries: if Vercel refuses a deployment, the next window
# carries the work.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

TOKEN_FILE="${1:-}"
if [ -z "$TOKEN_FILE" ] || [ ! -s "$TOKEN_FILE" ]; then
  echo 'usage: bash build/push.sh /path/to/token-file' >&2
  exit 2
fi

# The window: the first half hour after midnight and after noon, Cairo time.
HOUR=$(TZ=Africa/Cairo date +%H)
MIN=$(TZ=Africa/Cairo date +%M)
NOW=$(TZ=Africa/Cairo date '+%Y-%m-%d %H:%M %Z')
if ! { [ "$HOUR" = 00 ] && [ "$MIN" -lt 30 ] || [ "$HOUR" = 12 ] && [ "$MIN" -lt 30 ]; }; then
  if [ "$HOUR" -lt 12 ]; then NEXT="12:00 اليوم"; else NEXT="00:00 بكرة"; fi
  echo "REFUSED: $NOW ليس نافذة نشر. النافذة الجاية $NEXT بتوقيت القاهرة." >&2
  echo 'main moves twice a day. A push now is a deploy nobody asked for.' >&2
  exit 3
fi

# --- HTML safety, before anything else -------------------------------------
# Twice a push has broken pages: 13/12 took out 78, and on 26/12 a truncated
# lab/index.html (46747 bytes, body gone, <style> left open) was committed by a
# blanket `git add -A`. Three hard stops on every changed HTML file: a shrink
# over 10% against origin/main, an unclosed <style>/<script>, or <body> missing
# or doubled. A deliberate shrink passes with ALLOW_SHRINK=<path>.
# Never `git add -A`: add files by name and count them after the commit.
python3 build/check_html_safety.py --all || { echo 'GATE FAIL: check_html_safety (a page is broken: see the three lines above)'; exit 4; }

echo "window open: $NOW"

# Build on what is on the remote, never on a stale local main.
git fetch -q origin main
REMOTE=$(git rev-parse origin/main)
if ! git merge-base --is-ancestor "$REMOTE" HEAD; then
  echo "REFUSED: origin/main ($REMOTE) is not an ancestor of HEAD ($(git rev-parse --short HEAD))." >&2
  echo 'Rebase onto origin/main first; a push now would drop commits that are on the remote.' >&2
  exit 4
fi

# Nothing leaves this machine without the gates.
if ! bash build/publish.sh > /tmp/push-gates.out 2>&1; then
  echo 'REFUSED: the gates did not pass.' >&2
  grep -E 'GATE FAIL' /tmp/push-gates.out | head -5 >&2
  exit 5
fi
# The suite is two halves, and a push needs a success line from each of them. The combined
# line is printed by build/publish.sh only when both halves exited 0, but it is checked here
# as well: a wrapper edited to print it early must not be enough to move main.
for part in A B C; do
  grep -q "GATES-$part PASS" /tmp/push-gates.out || { echo "REFUSED: part $part printed no PASS line." >&2; exit 5; }
done
grep -E 'GATES PASS' /tmp/push-gates.out | tail -1

HEAD_SHA=$(git rev-parse HEAD)
git -c http.extraheader="Authorization: Basic $(printf 'x-access-token:%s' "$(cat "$TOKEN_FILE")" | base64 -w0)" \
    push -q origin HEAD:main
rm -f "$TOKEN_FILE"
AFTER=$(git ls-remote origin main | cut -f1)
if [ "$AFTER" != "$HEAD_SHA" ]; then
  echo "push finished but origin/main is $AFTER, not $HEAD_SHA" >&2
  exit 6
fi
echo "pushed $HEAD_SHA to main"
