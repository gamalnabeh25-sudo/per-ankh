#!/usr/bin/env python3
"""Regression cases for build/check_words.py.

Each case is a sentence and whether the guard should fail on it. The tanween
forms are here because the first version of the guard let them through: the
lookahead rejected a diacritic after the word, and إلهًا / إلهٌ / إلهٍ end in
one, so the ordinary accusative slipped past.

    python3 build/test_check_words.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_words as cw

CASES = [
    # our own prose, must fail
    ('كان الملك إلهًا في نظر الناس', True),
    ('هو إلهٌ عندهم', True),
    ('ما كان إلهٍ قط', True),
    ('هذا هو الإله الأكبر', True),
    ('عبدوا الآلهة جميعا', True),
    ('قال إن إله الحرب غاضب', True),
    ('وكان إلهًا آخر في الصعيد', True),
    ('الملك فرعوني اللقب', True),
    # the feminine and the suffixed forms: the first version of the guard let
    # every one of these through, because the lookahead required the word to end
    # right after إله and ة / ه / هم are letters
    ('نوت إلهة السماء', True),
    ('الإلهة نفتيس', True),
    ('إلههم واحد', True),
    ('آلهتهم كثيرة', True),
    ('وكانت إلهةً للسماء', True),
    # forms he kept, and text that is not ours, must pass
    ('هذه الفكرة الإلهية قديمة', False),
    ('الألوهية في مصر القديمة', False),
    ('كتابه «مصر الفرعونية» مرجع', False),
    ('المقال «الآلهة الكونية وفكرة الخلق»', False),
    ('«وكان الإله خنوم يعد أنه الإله الذي يخلق الإنسان»', False),
    # a real place name, not a description of a king
    ('مصطبة فرعون في سقارة', False),
]


def main():
    bad = 0
    for text, should_fail in CASES:
        plain, flags = cw.plain_text(text)
        problems = []
        cw.check_text(plain, flags, 'case', problems)
        got = bool(problems)
        if got != should_fail:
            bad += 1
            print('FAIL %-58s expected %s, got %s' % (
                text, 'fail' if should_fail else 'pass', 'fail' if got else 'pass'))
    print('%d cases, %d wrong' % (len(CASES), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
