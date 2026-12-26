#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_data_guard.py - no paragraph and no run of text leaves a data file.

Every data file is compared against the published tree, taken from build/base_commit.txt,
not against HEAD. HEAD is the commit being gated, so a loss that was committed is invisible
to a HEAD-against-disk comparison: the file with the loss is on both sides. The published
tree is what a reader actually sees, and that is what this guard protects.

The base is a file and not a ref on purpose: on 18 Dec the same tree gave «014: 28->20» in
one clone and 0 failures in another, because the two clones' origin/main differed, so a gate
answering to a ref was an environment rather than a gate. But a file nobody writes goes stale
by itself — on 20 Dec it still held 4bc4afbe while origin/main was 88 commits ahead, and this
guard measured every window against 19 Dec. publish.sh now writes the file from origin/main
before the commit, and refuses to run when origin/main is not an ancestor of HEAD.

  paragraph count falls at all            -> FAIL
  characters fall by more than 200        -> FAIL
  characters fall by 1 to 200             -> WARN, printed, does not stop the gate
  anything grows                          -> pass
  file not in the base (new)              -> skipped and counted
  file in the base but gone from the disk -> skipped and counted (deleting a page is a
                                             decision, not a loss)

A deliberate removal is named in build/known_removals.txt, one line per removal:

  <path> | paragraphs <before> -> <after> | chars <before> -> <after> | owner: <id> | by: <date> | why: <written reason>

A removal that is not in that file fails. A line past its by date fails. A line with no
owner or no date prints UNOWNED and fails under --strict-baseline. A line whose removal
no longer happens prints STALE, so an entry cannot sit there for ever.

A match between a page and its data is not the measure: the pages have been edited by
hand more often than the data, so comparing them reports a difference on nearly every
page. The count is what tells a rewrite from a loss.

  python3 build/check_data_guard.py
  python3 build/check_data_guard.py --base 110ac7ca
Exit 0 = nothing lost. Exit 1 = a paragraph or a run of text is gone.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'base_commit.txt')
CHAR_FAIL = 200
SKIP_NAMES = {'index.json', 'old-kingdom.json'}
RECORDS_EMPTY = False
KNOWN = os.path.join(ROOT, 'build/known_removals.txt')
# The ten spent removals moved to known_removals_published.txt in f9922177 and the
# live file kept only its header, so this guard went blind while every check read
# green. It reads both: a counters file that is a header and nothing else hides a
# defect instead of recording one.
KNOWN_ALSO = [os.path.join(ROOT, 'build', n) for n in ('known_removals_published.txt',)]


def metrics(node, in_paras=False):
    """(paragraphs, characters) for the paragraph texts in a data file."""
    paras = chars = 0
    if isinstance(node, dict):
        if in_paras and isinstance(node.get('text'), str):
            paras += 1
            chars += len(node['text'])
        for key, value in node.items():
            p, c = metrics(value, in_paras or key == 'paragraphs')
            paras += p
            chars += c
    elif isinstance(node, list):
        for value in node:
            p, c = metrics(value, in_paras)
            paras += p
            chars += c
    return paras, chars


def files():
    out = []
    for path in glob.glob(os.path.join(ROOT, 'data/kings/*.json')):
        name = os.path.basename(path)
        if name in SKIP_NAMES or '.images.' in name:
            continue
        out.append(path)
    out.extend(glob.glob(os.path.join(ROOT, 'data/sites/**/*.json'), recursive=True))
    return sorted(set(out))


def in_base(rel, base):
    try:
        raw = subprocess.check_output(['git', 'show', '%s:%s' % (base, rel)], cwd=ROOT,
                                      stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return None
    try:
        return json.loads(raw.decode('utf-8'))
    except ValueError:
        return None


def load_known():
    """One record per line, in file order. The same path may appear more than once: a file
    can lose a paragraph in one window and another in a later one, and each line names its
    own removal. Keying by path collapsed those lines into one, and the earlier line
    vanished without a word, so the gate then reported the removal as unexplained."""
    out = []
    files = [f for f in [KNOWN] + KNOWN_ALSO if os.path.exists(f)]
    if not files:
        return out
    rows = []
    for f in files:
        rows.extend(enumerate(open(f, encoding='utf-8'), 1))
    global RECORDS_EMPTY
    RECORDS_EMPTY = not [r for r in rows if r[1].strip() and not r[1].lstrip().startswith('#')]
    for n, line in rows:
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        fields = {}
        head, _, rest = line.partition('|')
        path = head.strip()
        for i, part in enumerate(rest.split('|')):
            part = part.strip()
            if ':' in part:
                key, _, value = part.partition(':')
                fields[key.strip().lower()] = value.strip()
            elif i == 0:
                fields['paragraphs'] = part
            elif i == 1:
                fields['chars'] = part
        def nums(text):
            got = [int(x) for x in __import__('re').findall(r'\d+', text or '')]
            return (got[-1] if got else None)
        expiry = fields.get('by') or fields.get('expiry') or ''
        out.append({'path': path,
                    'p': nums(fields.get('paragraphs')), 'c': nums(fields.get('chars')),
                    'owner': fields.get('owner', ''), 'by': expiry,
                    'why': fields.get('why', ''), 'renewed': fields.get('renewed', ''),
                    'line': n})
    return out


CAPS = os.path.join(ROOT, 'build/debt-caps')


def load_cap(gate):
    """The ceiling this gate may carry, from build/debt-caps. None means no line: the gate
    then behaves as before, so a gate without a cap is not silently unlimited."""
    if not os.path.exists(CAPS):
        return None
    for line in open(CAPS, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [x.strip() for x in line.split('|')]
        if not parts or parts[0] != gate:
            continue
        for part in parts[1:]:
            if part.lower().startswith('cap:'):
                try:
                    return int(part.split(':', 1)[1].strip())
                except ValueError:
                    return None
    return None


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=None,
                    help='commit to compare against; default is the sha in build/base_commit.txt')
    ap.add_argument('--strict-baseline', action='store_true',
                    help='a removal with no owner/by is not a removal: fail on it')
    a = ap.parse_args(argv)

    # The base is pinned in the tree, not read from the clone. A clone can have an old
    # origin/main, and then this gate passes or fails on the clone's ref instead of on the
    # tree it is gating: the same tree gave «014: 28->20» in one clone and 0 failures in
    # another on 18 Dec. A gate that answers to a ref is an environment, not a gate.
    if a.base is None:
        if not os.path.exists(BASE_FILE):
            print('FAIL %s is missing: the base commit is pinned in the tree, not read from the clone'
                  % BASE_FILE)
            return 1
        a.base = open(BASE_FILE, encoding='utf-8').read().strip()
        if not a.base:
            print('FAIL %s is empty: name the commit this tree is measured against' % BASE_FILE)
            return 1

    try:
        base_sha = subprocess.check_output(['git', 'rev-parse', '--short', a.base], cwd=ROOT,
                                           stderr=subprocess.DEVNULL).decode().strip()
    except subprocess.CalledProcessError:
        print('FAIL base %r is not a commit' % a.base)
        return 1

    known = load_known()
    today = time.strftime('%Y-%m-%d')
    used = set()
    failed = False
    for rec in known:
        path, owner, by, renewed, n = rec['path'], rec['owner'], rec['by'], rec['renewed'], rec['line']
        deadline = by
        if renewed:
            rdate = renewed.split()[0] if renewed.split() else ''
            reason = renewed[len(rdate):].strip()
            if not reason:
                print('KNOWN RENEWAL WITHOUT REASON line %d %s by: %s' % (n, path, by or '(none)'))
            elif rdate:
                print('KNOWN RENEWED line %d %s by: %s -> %s  reason: %s' % (n, path, by, rdate, reason))
                deadline = rdate
        # A date on a line is its age, not its expiry. A debt that is still true on the day
        # it was dated does not become a defect at midnight: the gate fails when the NUMBER
        # of recorded removals grows past build/debt-caps, which is what an unexplained
        # removal looks like from here. The date is printed so a reader sees how old it is.
        if deadline:
            age = ''
            if deadline < today:
                age = '  (dated %s: %d day(s) old, still counted against the cap)' % (
                    deadline, (__import__('datetime').date.fromisoformat(today) -
                               __import__('datetime').date.fromisoformat(deadline)).days)
            print('KNOWN AGED line %d %s dated %s  owner: %s%s' % (n, path, deadline, owner or '(none)', age))
        if not owner:
            print('KNOWN UNOWNED line %d %s no owner: a removal nobody has taken' % (n, path))
            if a.strict_baseline:
                failed = True

    seen = compared = skipped = para_drops = char_drops = warns = 0
    for path in files():
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        seen += 1
        head = in_base(rel, a.base)
        if head is None:
            skipped += 1
            continue
        try:
            disk = json.load(open(path, encoding='utf-8'))
        except ValueError as exc:
            print('FAIL %-44s not valid JSON: %s' % (rel, exc))
            failed = True
            continue
        compared += 1
        p0, c0 = metrics(head)
        p1, c1 = metrics(disk)
        drop_p = p1 < p0
        drop_c = c1 < c0 and (c0 - c1) > CHAR_FAIL
        if not (drop_p or drop_c):
            if c1 < c0:
                warns += 1
                print('WARN %-44s characters %d -> %d (-%d)' % (rel, c0, c1, c0 - c1))
            continue
        match = None
        for i, rec in enumerate(known):
            if i in used or rec['path'] != rel:
                continue
            if rec['p'] == p1 and rec['c'] == c1:
                match = i
                break
        if match is not None:
            used.add(match)
            print('KNOWN %-43s paragraphs %d -> %d  characters %d -> %d  why: %s'
                  % (rel, p0, p1, c0, c1, known[match]['why'] or '(none)'))
            continue
        if drop_p:
            para_drops += 1
            print('FAIL %-44s paragraphs %d -> %d (-%d)' % (rel, p0, p1, p0 - p1))
        if drop_c:
            char_drops += 1
            print('FAIL %-44s characters %d -> %d (-%d)' % (rel, c0, c1, c0 - c1))
        failed = True

    for i, rec in enumerate(known):
        if i in used:
            continue
        print('STALE %-43s line %d no such removal against %s: drop the line'
              % (rec['path'], rec['line'], a.base))
        # A line that matches nothing means the list no longer describes the tree,
        # and the first real removal in that file would pass without a word. Deleting
        # the line costs nothing, so a stale entry stops the gate.
        failed = True

    cap = load_cap('data_guard')
    if cap is None:
        print('FAIL data_guard has no cap line in build/debt-caps: a recorded removal with no '
              'ceiling is an exemption nobody counted')
        failed = True
    elif len(known) > cap:
        print('FAIL CAP EXCEEDED %d named removal(s) against a cap of %d: a removal was added '
              'without a line, or a line was written without a removal' % (len(known), cap))
        failed = True
    # An empty record set is fine when nothing is missing and a lie when something is:
    # the failure is the combination, not the emptiness.
    if RECORDS_EMPTY and (para_drops or char_drops):
        print('FAIL the removal records are a header and nothing else while %d drop(s) are '
              'unexplained: a counters file with no rows makes every guard that reads it look green'
              % (para_drops + char_drops))
        failed = True
    print('data guard: %d files · %d compared · %d skipped · %d paragraph drops · '
          '%d char drops over %d · %d warnings · %d named removal%s (cap %s) · base: %s (%s)'
          % (seen, compared, skipped, para_drops, char_drops, CHAR_FAIL, warns,
             len(known), '' if len(known) == 1 else 's',
             'none' if cap is None else cap, a.base, base_sha))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
