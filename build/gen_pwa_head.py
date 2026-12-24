#!/usr/bin/env python3
"""Put the PWA head lines into every page, once.

The installable-app path needs <link rel="manifest"> in the served HTML, not added later by
a script: a packager (PWABuilder, a TWA build) fetches the page without running JavaScript,
and a manifest it cannot see is a manifest that does not exist. So the tag goes in the head.

Three hundred pages, one line each, is the case this repository already has a rule for:
write the generator, not the files. This is that generator. It is idempotent — a page that
already carries the lines is left byte-identical, so running it twice is not a second edit.

  python3 build/gen_pwa_head.py            # report only
  python3 build/gen_pwa_head.py --write    # write the head lines
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LINES = (
    '<link rel="manifest" href="/manifest.webmanifest">'
    '<meta name="theme-color" content="#071321">'
)


def pages():
    for path in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT)
        if rel.startswith(('node_modules/', '_shots/')):
            continue
        yield rel, path


def main(argv):
    write = '--write' in argv
    changed = same = nohead = stubs = 0
    rows = []
    for rel, path in pages():
        html = open(path, encoding='utf-8').read()
        if '</head>' not in html:
            nohead += 1
            continue
        # A redirect stub is not an entry point: one link, no sections, and no data file
        # behind it. A manifest there would offer to install the stub, and the triplet gate
        # reads a changed page against the data file it does not have (142-amnmsw).
        body = html.split('<body', 1)[-1]
        if '<details' not in body and body.count('<a href') == 1 and '/kings/' in body:
            stubs += 1
            continue
        has_manifest = 'rel="manifest"' in html
        has_theme = 'name="theme-color"' in html
        if has_manifest and has_theme:
            same += 1
            continue
        add = ('' if has_manifest else '<link rel="manifest" href="/manifest.webmanifest">') + \
              ('' if has_theme else '<meta name="theme-color" content="#071321">')
        if write:
            open(path, 'w', encoding='utf-8').write(html.replace('</head>', add + '</head>', 1))
        changed += 1
        rows.append(rel)
    verb = 'wrote' if write else 'would write'
    print('%s head lines on %d page(s) · %d already had them · %d without a </head> · %d redirect stub(s) skipped'
          % (verb, changed, same, nohead, stubs))
    for r in rows[:8]:
        print('   ', r)
    if len(rows) > 8:
        print('    … and %d more' % (len(rows) - 8))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
