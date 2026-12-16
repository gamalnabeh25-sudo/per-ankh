#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_idempotent.py - a tool that writes pages must leave the same page behind twice.

Two tools in this folder added something to a page without asking whether they had
already done it. hide_empty_players.py appended `hidden style="display:none"` a second
time, and responsive_images.py wrapped the same <img> in another <picture> on every
run, leaving three nested <picture> elements on a king page. Neither shows in a
browser, and neither was caught by a gate.

Two modes:

  python3 build/check_idempotent.py            # scan the tree for the damage
  python3 build/check_idempotent.py --run      # run every page-writing tool twice in a
                                               # throwaway worktree at HEAD and compare

The scan is what publish.sh runs: it is cheap and it catches the shape of the damage.
The run is the real proof and belongs before a window, not on every publish.

A tool that needs arguments is not skipped in silence: it is listed in NEEDS_ARGS with
the reason and the arguments it wants, and it is printed on every run.
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Tools that write into pages. Each is run twice by --run.
PAGE_TOOLS = [
    'add_holders.py', 'gen_reference_lists.py', 'gen_tombs_links.py',
    'hide_empty_players.py', 'img_attrs.py', 'open_player.py',
    'responsive_images.py', 'wrap_number_ranges.py',
]
# Not run, with the reason written down.
NEEDS_ARGS = {
    'gen_sitemap.py': 'needs --write or --check',
    'quiz_build.py': 'needs a king id',
    'render_king.py': 'needs a king id',
}
NOT_RUN = {
    'gen_spoken.py': 'standing order from the owner: do not run it',
}

NESTED = re.compile(r'<(/?)picture\b')
DOUBLE_ATTR = re.compile(r'(hidden style="display:none"){2,}|(disabled aria-disabled="true"){2,}')


def pages():
    return sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def scan():
    bad = []
    for p in pages():
        s = open(p, encoding='utf-8', errors='replace').read()
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        depth = 0
        nested = 0
        for m in NESTED.finditer(s):
            if m.group(1):
                depth -= 1
            else:
                depth += 1
                if depth >= 2:
                    nested += 1
        if nested:
            bad.append('%s: %d <picture> nested inside another' % (rel, nested))
        if DOUBLE_ATTR.search(s):
            bad.append('%s: an attribute written twice' % rel)
    for b in bad[:20]:
        print('FAIL %s' % b)
    if len(bad) > 20:
        print('  ... and %d more' % (len(bad) - 20))
    print('idempotence guard: %d pages scanned · %d with damage from a repeated write'
          % (len(pages()), len(bad)))
    return 1 if bad else 0


def tree_of(path):
    subprocess.run(['git', 'add', '-A'], cwd=path, capture_output=True)
    return subprocess.check_output(['git', 'write-tree'], cwd=path).decode().strip()


def run():
    tmp = os.path.join(os.path.dirname(ROOT), '.idem-probe')
    subprocess.run(['git', 'worktree', 'remove', '--force', tmp], cwd=ROOT, capture_output=True)
    subprocess.run(['git', 'worktree', 'add', '-q', '--detach', tmp, 'HEAD'], cwd=ROOT)
    bad = 0
    try:
        for name in PAGE_TOOLS:
            p = os.path.join(tmp, 'build', name)
            if not os.path.exists(p):
                print('SKIP %-24s not in this tree' % name)
                continue
            t0 = tree_of(tmp)
            subprocess.run(['python3', 'build/' + name], cwd=tmp, capture_output=True)
            t1 = tree_of(tmp)
            subprocess.run(['python3', 'build/' + name], cwd=tmp, capture_output=True)
            t2 = tree_of(tmp)
            if t1 != t2:
                bad += 1
                print('FAIL %-24s changes the tree on a second run' % name)
            else:
                print('ok   %-24s first run changed=%s, second run changed=False'
                      % (name, t1 != t0))
        for name, why in sorted(NEEDS_ARGS.items()):
            print('SKIP %-24s %s' % (name, why))
        for name, why in sorted(NOT_RUN.items()):
            print('SKIP %-24s %s' % (name, why))
    finally:
        subprocess.run(['git', 'worktree', 'remove', '--force', tmp], cwd=ROOT, capture_output=True)
    print('idempotence run: %d of %d page tools change the tree on a second run'
          % (bad, len(PAGE_TOOLS)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(run() if '--run' in sys.argv else scan())
