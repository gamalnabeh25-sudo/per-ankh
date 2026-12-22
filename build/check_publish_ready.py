#!/usr/bin/env python3
"""فحص «صفحة جاهزة للنشر»: خمس فئات على نصوص صفحات الملوك.

المخرج سطر لكل ملاحظة: صفحة<TAB>قسم<TAB>فئة<TAB>النص
  python3 build/check_publish_ready.py            # كل الصفحات
  python3 build/check_publish_ready.py 043-mntwhtb-alraba
"""
import json, os, re, sys, glob

print("هذا الفاحص يغطي: حرف مش عربي · عنوانان متطابقان · مصدر بلا اسم · «فالـ» قبل اسم علم · اسم بصيغتين.")
print("ولا يغطي باقي فحوص القراءة: أرقام الإحالات · النص المكرر · اسم مصدر غايب عن المراجع · مفاتيح الأقسام · صيغة الإحالة.")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINGDIR = os.path.join(ROOT, 'data', 'kings')
NONARABIC = 'پچژگڤ'
CAT_NAMES = {
    'non_arabic_ours': 'حرف مش عربي في كلامنا',
    'non_arabic_quote': 'حرف المصدر داخل اقتباس',
    'duplicate_title': 'عنوانان متطابقان',
    'unnamed_source': 'مصدر بلا اسم',
    'fa_al_proper': '«فالـ» قبل اسم علم',
    'name_two_spellings': 'اسم علم بصيغتين',
}
# المصدر بلا اسم = موقع/مرجع نستخدمه ولا نسميه. «بعض الباحثين» ليست منه:
# هي جماعة يذكرها كتاب مسمّى، والكتاب هو المصدر ونسبته في الهامش. (قرار فرع 138)
# والبقية من قائمة 053 تبقى: «بعض العلماء» و«بعض المصادر» و«المصادر الأجنبية» مصادر بلا اسم.
UNNAMED = [r'موقع\s+أجنبي', r'موقع\s+إلكتروني', r'مصدر\s+أجنبي(?!ة)',
           r'بعض\s+المواقع', r'أحد\s+المواقع', r'مواقع\s+أجنبية', r'موقع\s+آخر',
           r'بعض\s+العلماء', r'بعض\s+المصادر', r'المصادر\s+الأجنبية']

FUNCTION = set('''من في على إلى عن أن إن ما لا هل ثم قد كان كانت هذا هذه ذلك التي الذي
بعد قبل بين عند حتى كل بعض غير سوى نحو مثل حول دون غير'''.split())

def page_texts(d):
    """(section_id, title, [texts]) لكل قسم."""
    out = []
    for s in d.get('sections', []):
        texts = [p.get('text') or '' for p in s.get('paragraphs', [])]
        out.append((s.get('id'), s.get('title') or '', texts))
    return out

def key_form(tok):
    """مفتاح للمقارنة: بلا «ال»، بلا تشكيل، ه/ة و ي/ى سواء."""
    t = re.sub(r'[\u064b-\u0652\u0670\u0640]', '', tok)
    t = t.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
    t = t.replace('ة', 'ه').replace('ى', 'ي')
    if t.startswith('ال') and len(t) > 4:
        t = t[2:]
    return t

def scan(path):
    d = json.load(open(path, encoding='utf-8'))
    if not isinstance(d, dict):
        return []
    slug = d.get('slug') or os.path.basename(path).replace('.json', '')
    rows = []
    secs = page_texts(d)

    # ١) حروف مش عربية
    for sid, _t, texts in secs:
        for tx in texts:
            spans = [(m.start(), m.end()) for m in re.finditer('«[^»]*»', tx)]
            for m in re.finditer('[' + NONARABIC + ']', tx):
                inq = any(a <= m.start() < b for a, b in spans)
                rows.append((slug, sid, 'non_arabic_quote' if inq else 'non_arabic_ours',
                             tx[max(0, m.start() - 30):m.start() + 30].replace('\n', ' ')))

    # ٢) عنوانان متطابقان في صفحة واحدة
    seen = {}
    for sid, title, _t in secs:
        if not title:
            continue
        seen.setdefault(title.strip(), []).append(sid)
    for title, sids in seen.items():
        if len(sids) > 1:
            rows.append((slug, ','.join(sids), 'duplicate_title', title))

    # ٣) مصدر بلا اسم
    for sid, _t, texts in secs:
        for tx in texts:
            for pat in UNNAMED:
                for m in re.finditer(pat, tx):
                    rows.append((slug, sid, 'unnamed_source',
                                 tx[max(0, m.start() - 40):m.start() + 40].replace('\n', ' ')))

    # ٤) «فالـ» قبل اسم علم: «فالX» حيث X نفسه يرد علما في الصفحة
    body = ' '.join(tx for _s, _tt, txs in secs for tx in txs)
    words = re.findall(r'[\u0621-\u064a]{3,}', body)
    bare = set()
    for w in words:
        k = key_form(w)
        bare.add(k)
    for sid, _t, texts in secs:
        for tx in texts:
            for m in re.finditer(r'(?<![\u0621-\u064a])فال([\u0621-\u064a]{3,})', tx):
                stem = key_form(m.group(1))
                with_al = 'ال' + m.group(1)
                al_alone = bool(re.search(r'(?<![\u0621-\u064a])' + with_al + r'(?![\u0621-\u064a])', body))
                if stem in bare and stem not in FUNCTION and not al_alone:
                    rows.append((slug, sid, 'fa_al_proper',
                                 tx[max(0, m.start() - 30):m.start() + 40].replace('\n', ' ')))

    # ٥) اسم علم بصيغتين: نفس المفتاح بحذف المسافات، وأشكال مختلفة
    flat = {}
    for m in re.finditer(r'[\u0621-\u064a]+(?:[ ][\u0621-\u064a]+)?', body):
        raw = m.group(0)
        k = key_form(raw).replace(' ', '')
        if len(k) < 7:
            continue
        flat.setdefault(k, set()).add(raw)
    STOP = ('أن ', 'إن ', 'ان ', 'ألا ', 'إلا ')
    for k, forms in flat.items():
        if len(forms) > 1 and not any(f.startswith(STOP) for f in forms):
            rows.append((slug, '-', 'name_two_spellings', ' / '.join(sorted(forms))))
    return rows

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    files = ([os.path.join(KINGDIR, a + '.json') for a in args] if args
             else sorted(glob.glob(os.path.join(KINGDIR, '*.json'))))
    files = [f for f in files if not f.endswith('.images.json')]
    allrows = []
    for f in files:
        if os.path.exists(f):
            allrows.extend(scan(f))
    for r in allrows:
        print('\t'.join(r))
    from collections import Counter
    c = Counter(r[2] for r in allrows)
    pages = {}
    for r in allrows:
        pages.setdefault(r[2], set()).add(r[0])
    import datetime
    print('\n# تشغيل: %s | الصفحات المفحوصة: %d' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), len(files)))
    print('# ملاحظات: %d في %d صفحة' % (len(allrows), len({r[0] for r in allrows})))
    for k in CAT_NAMES:
        print('#   %-22s %4d ملاحظة في %3d صفحة' % (CAT_NAMES[k], c.get(k, 0), len(pages.get(k, ()))))
    letters = Counter()
    for f in files:
        if os.path.exists(f):
            t = open(f, encoding='utf-8').read()
            letters.update(ch for ch in t if ch in NONARABIC)
    if letters:
        print('#   الحروف المش عربية: ' + ' '.join('%s=%d' % (a, b) for a, b in letters.most_common()))

if __name__ == '__main__':
    main()
