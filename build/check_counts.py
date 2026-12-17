#!/usr/bin/env python3
"""check_counts.py — a hand-written count must equal the thing it counts.

Why this exists: 07-virtual-museum.json carried `counts.records = 41` and seven
halls whose `records` arrays also hold 41 keys, plus a per-record `room` label whose
distribution (13/9/7/4/3/3/2) differed from the hall distribution (14/10/6/4/3/3/1).
Both totals were 41, so a total check would have passed while the plan drawn from
`halls` showed numbers no field agreed with. A count typed by hand drifts from the
array it describes, and the drift is invisible whenever the totals happen to agree.

Resolution order for a count-like integer `K` in object `O`:
  1. a sibling array in `O` with the same name (or an alias: records ~ items ~
     entries, halls ~ rooms ~ sections, sources ~ references ~ refs);
  2. failing that, an array of that name in an ANCESTOR object. This is what makes
     `counts: {halls: 7, records: 41}` checkable at all: the arrays live one level up;
  3. failing that, the SUM of same-named arrays in the descendant objects of `O`
     (e.g. `counts.blocks` against every `sections[i].blocks`);
  4. otherwise UNCHECKED — printed, never counted as a pass.

Ordinals are not counts. `n`, `number`, `id`, `order`, `index` and friends name a
thing (the 160th king, section 5 of 12); treating them as counters produced 145 and
11 false conflicts on two real files, which teaches a reader to ignore the checker.
They are skipped, and the number skipped is printed so the skip is visible.

Usage:  python3 build/check_counts.py PATH [PATH ...] [--fail-on-unchecked]
A path that does not exist is printed as MISSING and fails the run: a gate pointed at
a directory that is not there has checked nothing, and silence there reads as a pass.

Exit 1 on any MISMATCH or missing path. UNCHECKED does not fail by default, but it is always printed
and the summary names it separately, because a run that could not compare a counter
has not passed it.
"""
import json
import os
import re
import sys

ALIASES = [
    {'records', 'items', 'entries', 'pieces', 'objects', 'cards', 'photos', 'images', 'statues'},
    {'halls', 'rooms', 'sections'},
    {'sources', 'references', 'refs'},
]
COUNT_NAMES = {
    'count', 'total', 'records', 'items', 'entries', 'pieces', 'objects', 'cards',
    'photos', 'images', 'statues', 'halls', 'rooms', 'sections', 'paragraphs',
    'blocks', 'sources', 'references', 'refs',
}
ORDINALS = {'number', 'num', 'n', 'no', 'index', 'idx', 'id', 'order', 'seq', 'rank', 'position'}
GENERIC = {'count', 'total'}


def group_of(name):
    low = name.lower()
    for g in ALIASES:
        if low in g:
            return g
    return None


def walk(paths):
    for p in paths:
        if os.path.isfile(p) and p.endswith('.json'):
            yield p
            continue
        for dp, dn, fn in os.walk(p):
            if '/.git' in dp or '/node_modules' in dp:
                continue
            for f in sorted(fn):
                if f.endswith('.json'):
                    yield os.path.join(dp, f)


def descendant_arrays(node, name):
    """All arrays called `name` (or an alias of it) anywhere below node."""
    grp = group_of(name)
    out = []

    def rec(n):
        if isinstance(n, dict):
            for k, v in n.items():
                if isinstance(v, list) and (k.lower() == name.lower() or (grp and k.lower() in grp)):
                    out.append(v)
                rec(v)
        elif isinstance(n, list):
            for v in n:
                rec(v)

    rec(node)
    return out


def check_file(path, stats):
    try:
        doc = json.load(open(path, encoding='utf-8'))
    except Exception as exc:                      # noqa: BLE001
        stats['unreadable'].append((path, str(exc)))
        return
    out = stats['rows']

    def visit(node, where, ancestors, root):
        if isinstance(node, dict):
            local = {k: v for k, v in node.items() if isinstance(v, list)}
            for key, val in node.items():
                low = key.lower()
                if isinstance(val, int) and not isinstance(val, bool) and low in ORDINALS:
                    stats['ordinals'] += 1
                elif isinstance(val, int) and not isinstance(val, bool) and low in COUNT_NAMES:
                    if low in GENERIC:
                        local_arrays = [v for v in local.values() if isinstance(v, list)]
                        scope_arrays = local_arrays or [v for anc in reversed(ancestors)
                                                        for v in anc.values() if isinstance(v, list)]
                        if not scope_arrays:
                            out.append(('UNCHECKED', path, where + '/' + key, val))
                        elif val in [len(a) for a in scope_arrays]:
                            out.append(('OK', path, where + '/' + key, val))
                        else:
                            sizes = ', '.join(str(len(a)) for a in scope_arrays)
                            out.append(('MISMATCH', path, where + '/' + key,
                                        f'{val} stated; arrays beside it: {sizes}'))
                        stats['counters'] += 1
                        visit(val, where + '/' + str(key), ancestors + [node], root)
                        continue
                    grp = group_of(low)
                    target = None
                    scope = 'local'
                    for cand in [key] + ([c for c in local if c.lower() in grp] if grp else []):
                        if cand in local:
                            target, scope = cand, 'local'
                            break
                    if target is None:
                        for anc in reversed(ancestors):
                            for cand, arr in anc.items():
                                if isinstance(arr, list) and (cand.lower() == low or (grp and cand.lower() in grp)):
                                    target, scope = cand, 'ancestor'
                                    break
                            if target:
                                break
                    if target is None:
                        arrays = descendant_arrays(root, key)
                        if arrays:
                            total = sum(len(a) for a in arrays)
                            if total != val:
                                out.append(('MISMATCH', path, where + '/' + key,
                                            f'{val} stated, {total} summed over {len(arrays)} nested {key} arrays'))
                            else:
                                out.append(('OK', path, where + '/' + key, val))
                            stats['counters'] += 1
                            visit(val, where + '/' + str(key), ancestors + [node], root)
                            continue
                    if target is None:
                        out.append(('UNCHECKED', path, where + '/' + key, val))
                    elif len(local.get(target, ancestors_lookup(ancestors, target))) != val:
                        arr = local.get(target) if target in local else ancestors_lookup(ancestors, target)
                        out.append(('MISMATCH', path, where + '/' + key,
                                    f'{val} stated, {len(arr)} in {target} ({scope})'))
                    else:
                        out.append(('OK', path, where + '/' + key, val))
                    stats['counters'] += 1
                visit(val, where + '/' + str(key), ancestors + [node], root)
        elif isinstance(node, list):
            for i, val in enumerate(node):
                visit(val, where + f'[{i}]', ancestors, root)

    visit(doc, '', [], doc)


def ancestors_lookup(ancestors, name):
    for anc in reversed(ancestors):
        if name in anc and isinstance(anc[name], list):
            return anc[name]
    return []


def main(argv):
    paths = [a for a in argv if not a.startswith('--')]
    if not paths:
        print(__doc__)
        return 2
    missing = [p for p in paths if not os.path.exists(p)]
    for p in missing:
        print(f'MISSING  {p}  (path does not exist, so nothing under it was checked)')
    stats = {'rows': [], 'counters': 0, 'ordinals': 0, 'unreadable': []}
    for path in walk(paths):
        check_file(path, stats)
    rows = stats['rows']
    bad = [r for r in rows if r[0] == 'MISMATCH']
    unchecked = [r for r in rows if r[0] == 'UNCHECKED']
    for kind, path, where, detail in bad:
        print(f'{kind}  {path}  {where}  {detail}')
    for kind, path, where, detail in unchecked:
        print(f'{kind}  {path}  {where}  = {detail} (nothing to compare with)')
    for path, err in stats['unreadable']:
        print(f'UNREADABLE  {path}  {err}')
    print(f'\n{stats["counters"]} counters · {len(bad)} conflicts · {len(unchecked)} unchecked')
    if stats['ordinals']:
        print(f'({stats["ordinals"]} ordinal fields skipped: n/number/id/order — they name a thing, they do not count a set)')
    if unchecked:
        print('unchecked is not a pass: those counters have nothing to compare with, so this run cannot judge them.')
    if bad or missing:
        return 1
    if unchecked and '--fail-on-unchecked' in argv:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
