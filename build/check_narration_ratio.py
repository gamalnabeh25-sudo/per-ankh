#!/usr/bin/env python3
"""A section whose narration is longer than its paragraphs is carrying extra text.

`ca03346d` was meant to strip page citations from the narration. It added the stripped
sentence beside the cited one instead of replacing it, so a section can now say the same
thing twice and read perfectly. The shape of that defect is measurable: narration length
over the length of the paragraphs it narrates. A section that narrates its own text sits
near 1.0; a section with a second copy of itself goes well past it.

The threshold is 1.5: the longest healthy section on 2026-12-20 measured 1.25 and the
shortest duplicated one 1.82, so the line is in the gap, not on the edge.

  python3 build/check_narration_ratio.py [--limit 1.5] [--json]
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=float, default=1.5)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    over, checked = [], 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'data', 'kings', '*.json'))):
        if path.endswith('.images.json'):
            continue
        try:
            doc = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(doc, dict):
            continue
        for s in doc.get('sections', []):
            nar = s.get('narration') or ''
            paras = s.get('paragraphs') or []
            total = sum(len(p.get('text') or '') for p in paras)
            if not nar or not total:
                continue
            checked += 1
            r = len(nar) / total
            if r > a.limit:
                over.append({'page': os.path.basename(path)[:-5], 'section': s.get('id', ''),
                             'ratio': round(r, 2), 'narration': len(nar), 'paragraphs': total})
    if a.json:
        print(json.dumps({'checked': checked, 'over': len(over), 'limit': a.limit,
                          'sections': over}, ensure_ascii=False, indent=1))
    else:
        for x in over:
            print('OVER %-40s %-8s ratio=%.2f  narration=%d paragraphs=%d'
                  % (x['page'], x['section'], x['ratio'], x['narration'], x['paragraphs']))
        print('%d checked · %d over the limit (%.2f)' % (checked, len(over), a.limit))
    return 1 if over else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
