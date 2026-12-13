#!/usr/bin/env python3
"""Probe the data validator's citation rules with known-bad files.

A guard whose failure path is unreachable reads exactly like a guard that
passes, so each case below is built to fail on purpose. The stat case is the
one that mattered: a reference cited only from a stat was deleted on
2026-12-13 while its stat still cited it, and the validator said the file was
clean.

  python3 build/test_validate_data.py
"""
import json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_data as vd

def doc(slug, ids, stat_refs, para_refs=('1',)):
    return {
        'schema': 'per-ankh-king-content/1',
        'slug': slug,
        'references': [{'id': str(i), 'citation': 'مصدر %s' % i,
                        'url': 'https://example.invalid/%s' % i} for i in ids],
        'sections': [{'id': 's1', 'title': 'قسم', 'narration': 'نص',
                      'paragraphs': [{'text': 'نص الفقرة', 'refs': list(para_refs)}]}],
        'stats': [{'label': 'إحصاء', 'refs': list(stat_refs)}],
    }

def run(name, expect_error_substring, **kw):
    root = tempfile.mkdtemp()
    slug = kw['slug']
    os.makedirs(os.path.join(root, 'kings', slug), exist_ok=True)
    open(os.path.join(root, 'kings', slug, 'index.html'), 'w').close()
    path = os.path.join(root, 'data', 'kings', slug + '.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(doc(**kw), open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    old = vd.ROOT
    vd.ROOT = root
    try:
        errs, _warns = vd.check(path)
    finally:
        vd.ROOT = old
    hit = [e for e in errs if expect_error_substring and expect_error_substring in e]
    ok = bool(hit) if expect_error_substring else not errs
    print('%-4s %-46s %s' % ('PASS' if ok else 'FAIL', name, errs if errs else 'no errors'))
    return ok

def main():
    results = [
        # a reference cited only from a stat is cited; this is the case that
        # passed silently and cost a source
        run('ref cited only from a stat -> clean', None,
            slug='t-stat-only', ids=(1, 2, 3), stat_refs=('3',), para_refs=('1', '2')),
        # the same shape with the reference genuinely unused must still fail
        run('ref cited nowhere -> never-cited error', 'never cited',
            slug='t-orphan', ids=(1, 2, 3), stat_refs=('1',)),
        # a stat pointing at an id that does not exist must fail
        run('stat cites undefined id -> undefined error', 'undefined reference',
            slug='t-dangling', ids=(1, 2, 3), stat_refs=('9',)),
        # gaps in the reference ids must fail
        run('reference id gap -> sequential error', 'not sequential',
            slug='t-gap', ids=(1, 3, 4), stat_refs=('1',)),
    ]
    print('\n%d of %d probes passed' % (sum(results), len(results)))
    return 0 if all(results) else 1

if __name__ == '__main__':
    sys.exit(main())
