#!/bin/sh
# Every guard that can stop a deploy, in the order they run.
#
# This project is served as static files, so Vercel has no build step to hook:
# the gate lives here and every push goes through this script. A non-zero exit
# means do not push.
set -e
cd "$(dirname "$0")/.."

echo "== data"
python3 build/validate_data.py
echo "== words"
python3 build/check_words.py
echo "== letters: no Persian/Urdu lookalike inside Arabic text"
python3 build/check_letters.py
echo "== rebuilt pages"
python3 build/check_rebuild.py
echo "== fonts: size, glyphs and codepoints against the baseline"
# check_content_diff moved to build/postmerge.sh. It compares against the published branch, so
# before the merge every page the published tree has and this one has not reads as lost, and the
# gate is red every night for a reason that is not tonight's work. A gate that is always red is a
# gate everyone learns to step over.
echo "== content diff: moved to build/postmerge.sh, runs after the merge"
python3 build/check_orphans.py --render || { echo 'GATE FAIL: orphans'; exit 1; }
python3 build/font_guard.py numbers --fonts assets/fonts --baseline build/font-baseline.json
echo "== fonts: every character in the pages is drawn by a declared face"
python3 build/font_guard.py cmap --pages . --fonts assets/fonts
echo "== fonts: one family per text node, measured in a browser on a served page"
python3 -m http.server 8094 >/dev/null 2>&1 &
SRV=$!
sleep 2
python3 build/font_guard.py families --pages http://127.0.0.1:8094/index.html http://127.0.0.1:8094/kings/001-narmr/index.html
FAM=$?
kill $SRV 2>/dev/null || true
[ $FAM -eq 0 ] || { echo "families check failed"; exit 1; }
echo "all guards passed"
