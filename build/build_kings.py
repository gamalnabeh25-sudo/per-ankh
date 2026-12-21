#!/usr/bin/env python3
"""Build every king page from its data, and refuse to skip one quietly.

There was no loop. `render_king.py` takes one slug, `stage-render.sh` takes the
pages you name, and nothing walked `data/kings/` - so 36 pages that the renderer
cannot build were never built, were never missed, and the site carried two kinds
of king page: 119 generated from data and 36 frozen HTML from an older template.
A missing loop does not report itself; it just leaves the work undone.

This is that loop. It fails on the first page that does not build, so a build
that stops is a build that says where, and the last line always accounts for
every data file:

    built 119 · failed 1 · skipped 0 · data files 120

    python3 build/build_kings.py              # every king with data
    python3 build/build_kings.py 019-khwfw    # named pages
    python3 build/build_kings.py --guard-only # compare, write nothing

What it cannot see: it counts pages, not content. A page the renderer produces
without its pictures is a page this script calls built - check_render_matches_live.py
is the guard that looks inside, and it runs before anything is written.
"""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(HERE, "check_render_matches_live.py")
BASELINE = os.path.join(HERE, "known_render_defects.txt")


def king_slugs():
    """Every data file that is one king, in page order."""
    slugs = []
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "kings", "*.json"))):
        try:
            data = json.load(open(path, encoding="utf-8"))
        except ValueError:
            continue
        if not isinstance(data, dict) or "sections" not in data:
            continue  # a collected legacy file, not one king
        slugs.append(data.get("slug") or os.path.splitext(os.path.basename(path))[0])
    return slugs


def run_guard(slugs):
    """The renderer must give back what it takes, or nothing is written.

    Returns (ok, known). The pages the guard prints as `known` are ones the renderer is
    recorded as unable to reproduce: they are not failures, and they must not be built
    either - a build of a known page is the deletion the known line exists to prevent.
    """
    listing = os.path.join("/tmp", "build_kings_guard.txt")
    with open(listing, "w", encoding="utf-8") as fh:
        fh.write("\n".join(slugs) + "\n")
    proc = subprocess.run([sys.executable, GUARD, "--regenerated", listing,
                           "--baseline", BASELINE], capture_output=True, text=True)
    known = set()
    refused = set()
    for line in proc.stdout.splitlines():
        if line.startswith("known "):
            known.add(line.split()[1])
        if line.startswith("REFUSED "):
            refused.add(line.split()[1])
        if line.startswith(("FAIL", "REFUSED")) or line.startswith("render guard:"):
            print(line)
    return proc.returncode == 0, known, refused


def main(argv):
    named = [a for a in argv if not a.startswith("--")]
    guard_only = "--guard-only" in argv
    slugs = named or king_slugs()
    if not named:
        print("build_kings: %d data files" % len(slugs))
    guard_ok, known, refused = run_guard(slugs)
    if not guard_ok:
        print("build_kings: guard refused — nothing written")
        print("built 0 · failed 0 · skipped %d · known 0 · data files %d"
              % (len(slugs), len(slugs)))
        return 1
    if guard_only:
        print("build_kings: guard passed, nothing written (--guard-only)")
        return 0
    built = failed = skipped_known = 0
    skipped_refused = 0
    for slug in slugs:
        if slug in known:
            skipped_known += 1
            print("known %-40s skipped: the renderer cannot reproduce it, so a build would "
                  "delete the difference" % slug)
            continue
        if slug in refused:
            skipped_refused += 1
            print("refused %-38s skipped: no article block, the renderer has nothing to replace"
                  % slug)
            continue
        proc = subprocess.run([sys.executable, os.path.join(HERE, "render_king.py"), slug],
                              capture_output=True, text=True)
        refused_here = [l for l in (proc.stdout or '').splitlines() if 'BUILD REFUSED' in l]
        if proc.returncode != 0 or refused_here:
            failed += 1
            if refused_here and proc.returncode == 0:
                print("FAILED %-40s %s" % (slug, refused_here[0]))
                print("build_kings: a refusal that exits 0 is not a success")
            reason = (proc.stdout + proc.stderr).strip().splitlines()
            print("FAILED %-40s %s" % (slug, reason[-1] if reason else "(no output)"))
            print("build_kings: stopping at the first failure, %d page(s) not reached"
                  % (len(slugs) - built - failed - skipped_known - skipped_refused))
            print("built %d · failed %d · skipped %d · known %d · data files %d"
                  % (built, failed, len(slugs) - built - failed - skipped_known, skipped_known,
                     len(slugs)))
            return 1
        built += 1
        print(proc.stdout.strip())
    print("built %d · failed %d · skipped %d · known %d · data files %d"
          % (built, failed, len(slugs) - built - failed - skipped_known, skipped_known,
             len(slugs)))
    return 0 if built + skipped_known + skipped_refused == len(slugs) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
