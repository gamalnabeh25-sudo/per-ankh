# -*- coding: utf-8 -*-
"""Two-direction test for the citation and cross-page rules in build/gen_spoken.py.

Run from the repo root:  python3 /downloads/test_gen_spoken_citations.py
Each case asserts what must go AND what must stay, so a rule that removes too much
fails here as loudly as one that removes too little.
"""
import importlib.util, re, sys
TASH = re.compile(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
spec = importlib.util.spec_from_file_location('gs', 'build/gen_spoken.py')
gs = importlib.util.module_from_spec(spec); spec.loader.exec_module(gs)

CASES = [
    ('a citation of one name and a year goes',
     'يذكر ويلكنسون أنه لم يبنِ مجمعا كبيرا (دانهام 1978).',
     'لم يبن', 'دانهام'),
    ('a citation of two names and two years goes',
     'ويذكر ذلك استنادا إلى دراستين (درَيَر وكايزر 1980، سيدلماير 1996).',
     'استنادا', 'سيدلماير'),
    ('a citation with one year and no name goes',
     'وهناك رأي لاحق يغيّر بعض النسبة (تفييك 1998).',
     'رأي لاحق', 'تفييك'),
    ('a translation note STAYS: the owner ruled it is spoken',
     'ويذكر أنه حكم سنتين (بترجمة عن الإنجليزية: لا أكثر من أربع سنوات).',
     'بترجمة عن الإنجليزية', ''),
    ('a parenthetical with no year stays: it is an explanation',
     'وأن شطر الأرض (أي مملكة حور ومملكة ست) تحت سلطانه.',
     'أي مملكة حور', ''),
    ('a cross-page pointer goes whole',
     'يقول صالح إنها ابنة منكاورع. وللتفصيل راجع صفحة منكاورع.',
     'ابنة منكاورع', 'راجع صفحة'),
    ('a sentence that mentions a page but gives content stays',
     'وقد نبهنا عند كل ملك إلى اسم سليم ومكانه.',
     'اسم سليم', ''),
    ('a pointer written as «نحيل القارئ إلى صفحة» goes',
     'سليم حسن يتناول ملكا واحدا ولا يذكر الثاني. فنحيل القارئ إلى صفحة «نب إيراو الأول» ولا ننسب إليه نصا.',
     'يتناول ملكا واحدا', 'نحيل القارئ'),
    ('a pointer written as «في صفحة كذا» goes',
     'وهو ملك ضعيف الشهادات. وتجد تفاصيله في صفحة سمنرع.',
     'ضعيف الشهادات', 'في صفحة سمنرع'),
    ('a sentence about THIS page is the meta rule\'s job, not the pointer rule\'s',
     'لم نقرأ نصا يعرف به. في هذه الصفحة بيان بما لم نقرأه.',
     'لم نقرأ نصا', 'في هذه الصفحة'),
    ('a sentence with «صفحة» inside a quotation stays',
     'ويقول إن ما ورد «في صفحة واحدة من ثبت المراجع» لا يكفي.',
     'في صفحة واحدة', ''),
]

fails = 0
for name, src, must, mustnot in CASES:
    out = gs.spoken(src)
    flat = TASH.sub('', out)
    ok = (must in flat) and (not mustnot or mustnot not in flat)
    print(('PASS ' if ok else 'FAIL ') + name)
    print('      in : ' + src)
    print('      out: ' + out)
    if not ok:
        fails += 1
        print('      missing: %r | should not contain: %r' % (must, mustnot))
print('\n%d cases, %d fail' % (len(CASES), fails))
sys.exit(1 if fails else 0)
