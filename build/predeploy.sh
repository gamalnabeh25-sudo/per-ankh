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
echo "== rebuilt pages"
python3 build/check_rebuild.py
echo "== fonts: size, glyphs and codepoints against the baseline"
python3 build/font_guard.py numbers --fonts assets/fonts --baseline build/font-baseline.json
echo "== fonts: every character in the pages is drawn by a declared face"
python3 build/font_guard.py cmap --pages . --fonts assets/fonts
echo "all guards passed"
