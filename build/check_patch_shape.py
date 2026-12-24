#!/usr/bin/env python3
"""Refuse a patch that carries a document shell inside a page it is only editing.

A patch that puts a whole <head> and <body> into the middle of an existing page still passes
`git apply --check`: the context lines are all there, the hunk lands, and the page ends up with
two <body> elements. Fourteen pages were shipped that way in one patch on 2026-12-24 and the
only thing that caught it was a person reading the result.

So this reads a patch before it is sent and asks one question of every addition:

  does this added line open or close a document shell, in a file the patch is not creating?

A new page file is allowed exactly one of each - a page has to have a head and a body. A file
the patch only modifies is allowed none: it already had them, and a second one is a broken page.
The crude version of the rule - count the tags, refuse if there are more than there are files -
misses the real case, because fourteen files and fourteen <body> tags is exactly what the bug
looks like, and fourteen is not greater than fourteen. It is kept as a backstop for the shapes
this parse cannot see (a patch with no new-file markers at all).

  python3 build/check_patch_shape.py atlas-image-credits.patch
  python3 build/check_patch_shape.py --all /tmp/*.patch

Exit 1 if any patch is refused. Prints one line per patch either way.
"""
import glob
import os
import re
import sys

TAGS = ('<head>', '</head>', '<body>', '</body>')
# A tag counts wherever it opens the line, or after whitespace, so `<body class="x">` counts too.
OPENERS = {
    '<head>': re.compile(r'(^|\s)<head(\s[^>]*)?>'),
    '</head>': re.compile(r'</head\s*>'),
    '<body>': re.compile(r'(^|\s)<body(\s[^>]*)?>'),
    '</body>': re.compile(r'</body\s*>'),
}


def parse(path):
    """Return [(file, is_new, added_lines, removed_lines)] for one patch."""
    files = []
    cur = None
    new = False
    added = []
    removed = []
    for line in open(path, encoding='utf-8', errors='replace'):
        if line.startswith('diff --git '):
            if cur is not None:
                files.append((cur, new, added, removed))
            m = re.match(r'diff --git a/(\S+) b/(\S+)', line)
            cur = m.group(2) if m else line.strip()
            new = False
            added = []
            removed = []
            continue
        if line.startswith('new file mode'):
            new = True
            continue
        if line.startswith('--- ') and line.strip() == '--- /dev/null':
            new = True
            continue
        if line.startswith('+++ ') or line.startswith('--- '):
            continue
        if line.startswith('+') and not line.startswith('+++'):
            added.append(line[1:])
        elif line.startswith('-') and not line.startswith('---'):
            removed.append(line[1:])
    if cur is not None:
        files.append((cur, new, added, removed))
    return files


def check(path):
    files = parse(path)
    touched = len(files)
    counts = {t: 0 for t in TAGS}
    offenders = []
    for name, is_new, added, removed in files:
        body = '\n'.join(added)
        gone = '\n'.join(removed)
        for tag in TAGS:
            n = len(OPENERS[tag].findall(body))
            m = len(OPENERS[tag].findall(gone))
            if not n and not m:
                continue
            # A patch that rewrites a line which happens to carry </head> removes one and
            # adds one: the tag moved, it was not duplicated. Count the net, per file.
            net = n - m
            counts[tag] += net
            if not is_new and net > 0:
                offenders.append((name, tag, net))
    hard = [o for o in offenders]
    soft = {t: n for t, n in counts.items() if n > touched}
    return touched, counts, hard, soft


def main(argv):
    args = [a for a in argv if not a.startswith('-')]
    if '--all' in argv:
        args = sorted(glob.glob(args[0] if args else '*.patch'))
    if not args:
        print('patch shape: no patch named, so nothing was checked')
        return 1
    bad = 0
    for path in args:
        if not os.path.exists(path):
            print('%-46s MISSING' % os.path.basename(path))
            bad += 1
            continue
        touched, counts, hard, soft = check(path)
        label = os.path.basename(path)
        if hard:
            bad += 1
            print('REFUSED %-38s %d file(s); a document shell added to a file it only edits:' % (label, touched))
            for name, tag, n in hard:
                print('          %-46s %s x%d' % (name, tag, n))
        elif soft:
            bad += 1
            print('REFUSED %-38s %d file(s); more %s than files (backstop rule)'
                  % (label, touched, ', '.join('%s x%d' % (t, n) for t, n in soft.items())))
        else:
            detail = ', '.join('%s x%d' % (t, n) for t, n in counts.items() if n) or 'no document shell added'
            print('ok      %-38s %d file(s); %s' % (label, touched, detail))
    print('patch shape: %d patch(es) checked, %d refused' % (len(args), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
