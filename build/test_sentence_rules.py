#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The sentences that must NOT be flagged, and the ones that must.

On 2026-12-17 the content agent read all 31 sentences the gate flagged and 13 were fine.
One of them was a king's name: «نفر نفر وآتون» is Nfr-nfr.w-Jtn, and "fixing" the repeat
would have deleted a letter from a name. A gate whose list grows with false positives
teaches people to route around it, and then it guards nothing where it matters.

Each false positive is a case here and has to stay quiet. The last cases are the opposite:
a marker written differently («يستند إلى:») is still a sentence about the work and has to be
caught. The gate has to see the defect, not one phrasing of it.

  python3 build/test_sentence_rules.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sentence_rules import problems, split_sentences  # noqa: E402

MUST_PASS = [
    ('abbreviation د.', 'يقول به د. حسين عبد البصير إن الملك نارمر هو مينا.'),
    ('abbreviation ف. س.', 'وكانون ف. س. كوك يرى أن التاريخ أقدم من ذلك.'),
    ('abbreviation ص.', 'ورد في المصدر ص. ١٧٥ أن الملك حكم سبعا وعشرين سنة.'),
    ('name نفر نفر', 'ونفر نفر وآتون اسم من أسماء الشمس.'),
    ('name بي بي سي', 'وإذاعة بي بي سي نقلت الخبر.'),
    ('distributive ثلاثة ثلاثة', 'موزعة ثلاثة ثلاثة في صفين.'),
    ('short answer لا', 'وكتالوج المتروبوليتان لا.'),
    ('short answer لا 2', 'وصالح لا.'),
    ('short answer نعم', 'ويقول سليم إن اللوحة تخصه نعم.'),
]

MUST_FAIL = [
    ('marker يستند إلى', 'يستند إلى: لم أجد في مصادري المفتوحة نصا يعرفه.'),
    ('marker قراءة الصفحة', 'قراءة الصفحة: لم أجد في مصادري ما يثبت ذلك.'),
    ('dangling بـ', 'وتصفه الموسوعة البريطانية بـ.'),
    ('report with no speaker', 'يذكر أن الملك حكم سبعا وعشرين سنة.'),
]


def main():
    ok = True
    for name, text in MUST_PASS:
        for sent in split_sentences(text):
            r = problems(sent)
            if r:
                ok = False
                print('FAIL %-28s flagged %s | %s' % (name, r, sent[:60]))
    for name, text in MUST_FAIL:
        for sent in split_sentences(text):
            r = problems(sent)
            if not r:
                ok = False
                print('FAIL %-28s NOT flagged | %s' % (name, sent[:60]))
    print('sentence rules: %d must-pass, %d must-fail -> %s'
          % (len(MUST_PASS), len(MUST_FAIL), 'pass' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
