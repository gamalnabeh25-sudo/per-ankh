#!/usr/bin/env python3
"""Flag questions a reader can answer without reading the page.

The rule: every option must be in the same unit and the same order of magnitude
as the others, so that choosing among them still needs the page. A question whose
distractors are obviously silly (metres against centimetres, 4 against 400) is a
question about units, not about knowledge.
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNITS = {
    'متر': 'metre', 'مترا': 'metre', 'أمتار': 'metre', 'كيلومتر': 'metre',
    'سم': 'centimetre', 'سنتيمترا': 'centimetre', 'سنتيمتر': 'centimetre',
    'ذراع': 'cubit', 'قدم': 'foot', 'بوصة': 'inch',
    'طن': 'mass', 'كيلو': 'mass', 'جرام': 'mass',
    'سنة': 'time', 'سنين': 'time', 'عام': 'time', 'أعوام': 'time', 'عاما': 'time',
    'شهر': 'time', 'يوما': 'time', 'قرن': 'time',
    'هكتار': 'area', 'فدان': 'area', 'مربعا': 'area',
    'درجة': 'angle', 'مئوية': 'temp',
}
NUM = re.compile(r'(\d[\d.,]*)')


def units_in(text):
    found = set()
    t = text
    if re.search(r'(متر|كيلومتر)\w*\s*مربع', t):
        found.add('area')
        t = re.sub(r'(متر|كيلومتر)\w*\s*مربع\w*', ' ', t)
    if re.search(r'سنتيمتر', t):
        found.add('centimetre')
        t = re.sub(r'سنتيمتر\w*', ' ', t)
    if re.search(r'(?<!\w)سم(?!\w)', t):
        found.add('centimetre')
    if re.search(r'كيلومتر', t):
        found.add('metre')
        t = re.sub(r'كيلومتر\w*', ' ', t)
    if re.search(r'متر', t):
        found.add('metre')
        t = re.sub(r'متر\w*', ' ', t)
    for word, kind in UNITS.items():
        if re.search(r'(?<![\w])' + re.escape(word) + r'(?![\w])', t):
            found.add(kind)
    return found


def numbers_in(text):
    out = []
    for m in NUM.finditer(text):
        try:
            out.append(float(m.group(1).replace(',', '')))
        except ValueError:
            pass
    return out


def audit_question(q, opts, answer):
    problems = []
    correct = frozenset(units_in(opts[opts.index(answer)]))
    for o in opts:
        if o == answer:
            continue
        other = frozenset(units_in(o))
        if correct and other and correct != other:
            problems.append('the answer is in %s but «%s» is in %s'
                            % ('+'.join(sorted(correct)), o[:34], '+'.join(sorted(other))))
            break
    nums = []
    for o in opts:
        nums += numbers_in(o)
    if len(nums) >= 2:
        lo, hi = min(nums), max(nums)
        if lo > 0 and hi / lo >= 100:
            problems.append('order of magnitude %g to %g' % (lo, hi))
    if any(o.strip() == '' for o in opts):
        problems.append('empty option')
    return problems


def main():
    flagged = 0
    total = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'data', 'quiz', '**', '*.json'), recursive=True)):
        if os.path.basename(path) == 'bank.json':
            continue
        rel = os.path.relpath(path, os.path.join(ROOT, 'data', 'quiz'))[:-5]
        data = json.load(open(path, encoding='utf-8'))
        for n, q in enumerate(data.get('questions', []), 1):
            total += 1
            probs = audit_question(q, q['o'], q['o'][q['a']])
            if probs:
                flagged += 1
                print('%s q%d: %s | %s' % (rel, n, '; '.join(probs), q['q'][:70]))
    print('%d questions, %d flagged' % (total, flagged))


if __name__ == '__main__':
    main()
