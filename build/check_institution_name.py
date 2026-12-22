#!/usr/bin/env python3
"""check_institution_name.py - UCL is called by its own name, everywhere, or the publish stops.

UCL is University College London. Its Arabic name is the one this gate writes below.
The other name, the one this gate looks for, is University of London - a different
institution. On 2026-12-22 the site carried that wrong name in 25 built pages, 25 data
files and 69 spoken files, and every gate was green: no gate knew an institution's name.
This one does.

Why a gate and not a one-off fix: agents work on trees they can see, and a patch built
on a tree older than the correction puts the wrong name back. The fix happened once by
hand; the name coming back is the thing that repeats.

  python3 build/check_institution_name.py
  python3 build/check_institution_name.py --fix     # repair the tree, then check again

Two kinds of file are allowed to carry the wrong name, and the run prints them so they
are never hidden: this gate (it has to name what it looks for) and the content-diff
baseline (its why-lines record what was corrected). The homepage is the owner's page:
it carries three occurrences, it is his to correct, and this gate allows them by name
and by count. It never rewrites index.html.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRONG = '\u062c\u0627\u0645\u0639\u0629 \u0644\u0646\u062f\u0646'
RIGHT = '\u0643\u0644\u064a\u0629 \u0644\u0646\u062f\u0646 \u0627\u0644\u062c\u0627\u0645\u0639\u064a\u0629'
HOMEPAGE = 'index.html'
HOMEPAGE_ALLOWED = 3
ALLOW = ('build/check_institution_name.py', 'build/known_content_diff.txt')
SUFFIXES = ('.html', '.json', '.md', '.py', '.txt', '.js', '.mjs', '.css')
SKIP_DIRS = ('.git', '__pycache__', 'node_modules')


def tracked_and_new():
    """Every text file the tree would ship: tracked plus untracked, so a patch that
    arrives as a new file is seen before it is committed."""
    out = []
    for args in (['git', 'ls-files', '-z'], ['git', 'ls-files', '-o', '--exclude-standard', '-z']):
        try:
            raw = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=120).stdout
        except Exception:
            raw = ''
        out.extend(p for p in raw.split('\0') if p)
    seen, files = set(), []
    for p in out:
        if p in seen:
            continue
        seen.add(p)
        if not p.endswith(SUFFIXES):
            continue
        if any(part in SKIP_DIRS for part in p.split('/')):
            continue
        files.append(p)
    return files


def scan(files):
    hits = {}
    for rel in files:
        try:
            text = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        n = text.count(WRONG)
        if n:
            hits[rel] = n
    return hits


def fix(files):
    changed = 0
    for rel in files:
        if rel == HOMEPAGE or rel in ALLOW:
            continue
        path = os.path.join(ROOT, rel)
        try:
            text = open(path, encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        if WRONG not in text:
            continue
        open(path, 'w', encoding='utf-8').write(text.replace(WRONG, RIGHT))
        changed += 1
        print('fixed: %s' % rel)
    return changed


def main(argv):
    if '--fix' in argv:
        n = fix(tracked_and_new())
        print('repaired %d file(s)' % n)
    files = tracked_and_new()
    hits = scan(files)
    elsewhere = {p: n for p, n in hits.items() if p != HOMEPAGE and p not in ALLOW}
    home = hits.get(HOMEPAGE, 0)
    right = 0
    for rel in files:
        try:
            right += open(os.path.join(ROOT, rel), encoding='utf-8').read().count(RIGHT)
        except (UnicodeDecodeError, OSError):
            pass
    if elsewhere:
        print('institution name: FAIL - %d file(s) still call UCL by the wrong name' % len(elsewhere))
        for p, n in sorted(elsewhere.items(), key=lambda kv: -kv[1])[:20]:
            print('  %-56s %d' % (p, n))
        print('  the right name is the one this gate writes; run it with --fix, or fix the patch that carried it')
        print('institution name: %d file(s) wrong' % len(elsewhere))
        return 1
    if home > HOMEPAGE_ALLOWED:
        print('institution name: FAIL - %s carries %d, allowed %d' % (HOMEPAGE, home, HOMEPAGE_ALLOWED))
        print('  the homepage is the owner\'s page; this gate does not rewrite it and does not let it grow')
        return 1
    print('institution name: 0 elsewhere · %s %d (allowed %d, the owner\'s page) · right name on %d · '
          'documentation %d' % (HOMEPAGE, home, HOMEPAGE_ALLOWED, right, len(ALLOW)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
