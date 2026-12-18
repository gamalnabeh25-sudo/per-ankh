#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_no_internal_paths.py - a file that is not for the public does not ship.

The tombs batch arrives with its own audit trail next to the pages:

    sites/01-hdbh-algyzh/tombs/g7650/record.json
    sites/01-hdbh-algyzh/tombs/_checks/textgate-accept.json

«_checks does not get published» was a sentence in a plan, and a sentence is not a
gate: the whole directory is copied to the host, so the audit trail would be readable
at a URL nobody meant to publish. Any path under sites/ with a segment that starts
with an underscore is material for us, not for a visitor, and it fails the run.

  python3 build/check_no_internal_paths.py            # every tracked file under sites/
  python3 build/check_no_internal_paths.py --root DIR # the same on an unpacked batch
"""
import os
import subprocess
import sys


def tracked(root):
    out = subprocess.run(['git', 'ls-files', 'sites/'], cwd=root,
                         capture_output=True, text=True).stdout
    return [p for p in out.split('\n') if p.strip()]


def walk(root):
    out = []
    for base, dirs, files in os.walk(os.path.join(root, 'sites')):
        for f in files:
            out.append(os.path.relpath(os.path.join(base, f), root))
    return out


def offenders(paths):
    bad = []
    for p in paths:
        parts = p.split('/')
        if parts and parts[0] == 'sites':
            for seg in parts[1:-1]:
                if seg.startswith('_'):
                    bad.append(p)
                    break
    return bad


def main(argv):
    root = os.path.abspath('.')
    if '--root' in argv:
        root = os.path.abspath(argv[argv.index('--root') + 1])
    paths = walk(root) if '--root' in argv else tracked(root)
    bad = offenders(paths)
    print('%d path(s) under sites/ · %d in a folder meant for us, not for a visitor'
          % (len(paths), len(bad)))
    for p in bad[:20]:
        print('FAIL %s' % p)
    if bad:
        print('FAIL %d path(s) under sites/ sit in an underscore folder and would be published'
              % len(bad))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
