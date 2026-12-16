#!/bin/sh
# The content diff compares the tree against the published branch, so it can only pass when
# the published branch is already an ancestor of what is being gated. Until the merge, every
# page that the published tree carries and this tree does not is "lost", and the gate is red
# every night for a reason that has nothing to do with tonight's work.
#
# So it lives here and runs after the merge, not before the push.
#
#   git merge origin/main
#   sh build/postmerge.sh
#
set -e
cd "$(dirname "$0")/.."

python3 build/check_content_diff.py --strict-baseline
echo 'POST-MERGE PASS'
