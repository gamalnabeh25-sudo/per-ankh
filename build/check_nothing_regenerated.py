#!/usr/bin/env python3
"""Say whether this build rewrote a king page, and fail if it did.

publish.sh gates; it does not build. Nothing in it writes a page, so a guard that compared
the renderer's output there could only ever print «not applicable» — and a gate that always
says that teaches everyone to skip it. The renderer's guard belongs in front of the thing
that writes (build/stage-render.sh); what belongs here is the claim that the build did not
write at all.

  python3 build/check_nothing_regenerated.py --stamp /tmp/publish-stamp.XXXX
  python3 build/check_nothing_regenerated.py            # no stamp: count what is newer
                                                       # than build/base_commit.txt
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv):
    stamp = None
    if '--stamp' in argv:
        i = argv.index('--stamp')
        stamp = argv[i + 1] if i + 1 < len(argv) else None
    if stamp and not os.path.exists(stamp):
        sys.exit('nothing-regenerated: no stamp at %s' % stamp)
    pages = subprocess.run(['git', 'ls-files', 'kings/*/index.html'], cwd=ROOT,
                           capture_output=True, text=True).stdout.split()
    if stamp:
        ref = os.path.getmtime(stamp)
    else:
        base = os.path.join(ROOT, 'build', 'base_commit.txt')
        ref = os.path.getmtime(base) if os.path.exists(base) else 0
    written = [p for p in pages if os.path.exists(os.path.join(ROOT, p))
               and os.path.getmtime(os.path.join(ROOT, p)) > ref]
    print('nothing-regenerated: %d page(s) rewritten since %s'
          % (len(written), 'the run started' if stamp else 'the base commit'))
    for p in written[:20]:
        print('  REWRITTEN %s' % p)
    if len(written) > 20:
        print('  ... and %d more' % (len(written) - 20))
    if written:
        print('nothing-regenerated: publish.sh does not build. A page rewritten during a '
              'publish means something else wrote it, and the render guard did not run first.')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
