# -*- coding: utf-8 -*-
"""Two-direction test for the date expansion in build/gen_spoken.py (2026-12-16).

Run from the repo root:  python3 /downloads/test_gen_spoken_years.py
Both directions are asserted in the same run, and once in the same sentence,
because a test that covers only the year case lets the file-number bug back in.
"""
import importlib.util, sys
spec = importlib.util.spec_from_file_location('gs', 'build/gen_spoken.py')
gs = importlib.util.module_from_spec(spec); spec.loader.exec_module(gs)

CASES = [
    # (name, input, must contain, must not contain)
    ('year with BC is expanded to a full year',
     'وأن حكمه وقع في نحو 1134/32ق.م.',
     '1134 أو 1132', '1134 أو 32'),
    ('year range with BC is expanded at both ends',
     'حكم نحو 1152/51–1145/44ق.م.',
     'من 1152 أو 1151 إلى 1145 أو 1144 قبل الميلاد', 'أو 51'),
    ('a pair led by «في نحو» is a date even with no BC after it',
     'حكم في نحو 1125/21–1107/03 من الأسرة',
     'من 1125 أو 1121 إلى 1107 أو 1103', 'أو 21'),
    ('a full alternate stays full',
     'من 1107/03 إلى 1103/1099ق.م.',
     '1103 أو 1099', '1199'),
    ('a Rieholt file number is not a year',
     'يحيل ثبت مراجعها إلى ريهولت 1997 /6، أي الأسرة السابعة عشرة.',
     '1997 /6', '1997 أو'),
    ('a page range is not a year',
     'وقال إن ذلك في ص395-396 من الجزء.',
     'ص395-396', 'من 395'),
    ('a named file number is not a year',
     'في ملف 13/47، أي في أواخر الأسرة الثالثة عشرة.',
     'ملف 13/47', 'أو 47'),
    ('a plain dash range is still read as words',
     'حجرة دفنها في موسم 1920-1921 فكانت مايت.',
     'من 1920 إلى 1921', '1920-1921'),
    ('a page range led by «ص» is left alone',
     'قُرئت الصفحات من ص٢٠٣-٢٣٠ في الفصل.',
     'ص٢٠٣-٢٣٠', 'صمن'),
    # both directions in one sentence, which is the case the two rules must survive
    ('a date and a file number in one sentence',
     'حكم نحو 1142/40–1134/32ق.م، ويحيل ثبت المراجع إلى ملف 17/6.',
     'من 1142 أو 1140 إلى 1134 أو 1132 قبل الميلاد', 'أو 6'),
]

fails = 0
for name, src, must, mustnot in CASES:
    out = gs.spoken(src)
    ok = (must in out) and (mustnot not in out)
    print(('PASS ' if ok else 'FAIL ') + name)
    print('      in : ' + src)
    print('      out: ' + out)
    if not ok:
        fails += 1
        print('      missing: %r  |  should not contain: %r' % (must, mustnot))
print('\n%d cases, %d fail' % (len(CASES), fails))
sys.exit(1 if fails else 0)
