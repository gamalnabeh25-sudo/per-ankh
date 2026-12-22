#!/usr/bin/env python3
"""foldsearch — بحث مقاوم للتشويه في النصوص العربية. تقرير فقط.

سبب وجود هذا الملف
-------------------
الشجرة فيها أربع عشرة نسخة من دالة norm() في أربع عشرة سكربت، كل واحدة بقوة
مختلفة: بعضها يطوي الهمزات والتاء المربوطة والياء، وبعضها لا يطوي شيئًا غير
المسافات. فكل سكربت يرى نصًا مختلفًا عن الآخر، و«صفر» في مخرج سكربت لا يعني أن
النص غير موجود — يعني فقط أن ذلك السكربت بعينه لم يره.

المثال الذي أنتج هذا الملف: «وادي الملوك» تُرجع صفرًا في البحث الحرفي، و٤٩ بعد
الطوي، لأن الطبعة تطبعها «وادى الملوك» و«وادي» بأشكال مختلفة عبر الصفحات.
وكذلك طبقة النص الرقمية في بعض الأجزاء تسقط صفحات كاملة: الجزء التاسع ص٢٢١ نصها
كامل في الصورة وغير موجود في طبقة النص خالص.

القاعدة الملزمة
---------------
fold() تطوي ولا تقارن ولا تحذف ولا تُصدر حكمًا. هي ترجع نصًا، والمستدعي هو الذي
يقرر. أي دالة تطبيع تحكم بنفسها تصبح بوابة خفية، وهذا الملف ليس بوابة: مخرجه
تقرير، ورمز خروجه صفر دائمًا، ولا يمنع نشرًا.

الاستعمال كمكتبة
----------------
    from foldsearch import fold
    if fold(needle) in fold(haystack):
        ...

الاستعمال كأداة
---------------
    python3 build/foldsearch.py --needle "وادي الملوك"
    python3 build/foldsearch.py --audit            # قياس عمى البحث في الشجرة
    python3 build/foldsearch.py --needle-file /tmp/needles.txt --path 'data/kings/*.json'

أول سطر في المخرج دائمًا:  raw N · folded M
حتى يظهر الفرق قبل أي تفصيل.
"""
import argparse
import glob
import html as htmllib
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TASHKEEL = re.compile(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]')
INVISIBLE = re.compile(r'[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\u00ad]')
DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
LETTERS = str.maketrans({
    'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا',
    'ى': 'ي', 'ئ': 'ي', 'ؤ': 'و', 'ة': 'ه',
    'ک': 'ك', 'ی': 'ي', 'ۀ': 'ه',
})
PUNCT = re.compile(r'[«»"\'\(\)\[\]{}،؛:!؟?.,،\-–—_/\\|]+')

# الأرقام العربية في الكتب تُطبع أحيانًا بفاصل آلاف أو بمسافات داخل الرقم نفسه.
SPACES = re.compile(r'\s+')


def fold(s: str) -> str:
    """يرجع النص مطويًّا للمقارنة. لا يقارن ولا يحذف ولا يحكم.

    الطوي: NFKC · إزالة التشكيل والتطويل والمحارف غير المرئية · توحيد الأرقام ·
    توحيد الهمزات والألف المقصورة والتاء المربوطة · تحويل الترقيم إلى مسافات.
    """
    if s is None:
        return ''
    s = htmllib.unescape(str(s))
    s = unicodedata.normalize('NFKC', s)
    s = TASHKEEL.sub('', s)
    s = s.replace('\u0640', '')
    s = INVISIBLE.sub('', s)
    s = s.translate(DIGITS)
    s = s.translate(LETTERS)
    s = PUNCT.sub(' ', s)
    s = SPACES.sub(' ', s).strip()
    return s


def raw_count(needle: str, hay: str) -> int:
    """عدد مرات ظهور الإبرة حرفيًّا (بعد فك كيانات HTML فقط)."""
    return htmllib.unescape(hay).count(needle)


def folded_spans(needle: str, hay: str):
    """مواضع الإبرة بعد الطوي، مع النص الأصلي الذي قابلها.

    نطابق كلمة بكلمة بعد طوي كل كلمة، ثم نرجع الكلمات الأصلية كما هي، لأن
    المطلوب أن يرى القارئ الصيغة المشوّهة نفسها («وادى الملوك» · «أُوزير»)، لا أن
    يقرأ رقمًا ولا سطرًا طويلًا لا يدري أين الإبرة فيه.
    """
    fn_words = fold(needle).split()
    if not fn_words:
        return []
    k = len(fn_words)
    out = []
    for line in htmllib.unescape(hay).splitlines():
        words = line.split()
        if len(words) < k:
            continue
        folded_words = [fold(w) for w in words]
        for i in range(len(words) - k + 1):
            if folded_words[i:i + k] == fn_words:
                out.append(' '.join(words[i:i + k]))
    return out


def iter_texts(patterns):
    """يمشي على الملفات المطلوبة ويرجع (المسار، النص)."""
    for pat in patterns:
        for path in sorted(glob.glob(os.path.join(ROOT, pat))):
            try:
                with open(path, encoding='utf-8') as fh:
                    yield os.path.relpath(path, ROOT), fh.read()
            except (UnicodeDecodeError, OSError):
                continue


DEFAULT_PATHS = ('data/kings/*.json', 'kings/*/index.html')


def cmd_needle(needles, patterns, quiet=False):
    total_raw = total_folded = 0
    details = []
    for needle in needles:
        raw = folded = 0
        samples = []
        for path, text in iter_texts(patterns):
            r = raw_count(needle, text)
            raw += r
            spans = folded_spans(needle, text)
            folded += len(spans)
            if spans and len(samples) < 3:
                samples.extend(f'{path}: «{s}»' for s in spans[:3 - len(samples)])
        total_raw += raw
        total_folded += folded
        details.append((needle, raw, folded, samples))

    print(f'raw {total_raw} · folded {total_folded}')
    if quiet:
        return 0
    for needle, raw, folded, samples in details:
        flag = '  ← عمى البحث' if raw == 0 and folded > 0 else ''
        print(f'\n«{needle}»  raw {raw} · folded {folded}{flag}')
        for s in samples:
            print(f'    {s}')
    return 0


QUOTED = re.compile(r'«([^»]{3,60})»')


def load_corpus(patterns, corpus_dir=None):
    """يقرأ الملفات مرة واحدة ويحتفظ بالنص الخام والمطوي معًا.

    القياس على الشجرة يحتاج آلاف العبارات، وقراءة الملفات لكل عبارة تجعل الأداة
    بطيئة إلى حد أن أحدًا لن يشغلّها. فالقراءة مرة، والطوي مرة، والبحث بعدهما.
    """
    corpus = []
    for path, text in iter_texts(patterns):
        plain = htmllib.unescape(text)
        corpus.append((path, plain, fold(plain)))
    if corpus_dir:
        # نصوص المصادر خارج الشجرة: هذا هو الموضع الذي يُقاس فيه عمى طبقة النص،
        # لأن العبارة التي نبحث عنها موجودة في الكتاب لا في صفحتنا.
        for path in sorted(glob.glob(os.path.join(corpus_dir, '*.txt'))):
            try:
                with open(path, encoding='utf-8', errors='replace') as fh:
                    plain = fh.read()
            except OSError:
                continue
            corpus.append((path, plain, fold(plain)))
    return corpus


def cmd_audit(patterns, limit=40, corpus_dir=None):
    """يقيس عمى البحث: كم عبارة موجودة في الشجرة ولا يراها البحث الحرفي.

    نأخذ العبارات بين «» من ملفات الداتا (أسماء أعلام ومصطلحات كتبناها بأنفسنا)،
    ونبحث عنها في الشجرة كلها. العبارة التي تُرجع صفرًا حرفيًّا وأكثر من صفر
    مطويًّا هي عيّنة على نص موجود لا يراه البحث الحرفي.
    """
    needles = []
    seen = set()
    for path, text in iter_texts(('data/kings/*.json',)):
        for m in QUOTED.finditer(text):
            n = m.group(1).strip()
            if len(n) < 8 or ' ' not in n:
                continue
            if n and n not in seen and not n.isdigit():
                seen.add(n)
                needles.append(n)

    # حين يُعطى مجلد المصادر، يكون هو وحده ما نبحث فيه: العبارة موجودة في صفحتنا
    # بحكم أنها مأخوذة منها، والسؤال هو هل يراها البحث في نص المصدر.
    corpus = load_corpus(('',) if corpus_dir else patterns, corpus_dir=corpus_dir)
    blind = []
    for needle in needles:
        raw = sum(plain.count(needle) for _, plain, _ in corpus)
        if raw:
            continue
        folded_needle = fold(needle)
        if not folded_needle:
            continue
        folded = sum(ftext.count(folded_needle) for _, _, ftext in corpus)
        if folded:
            blind.append((needle, folded))

    print(f'raw 0 · folded > 0 : {len(blind)} من {len(needles)} عبارة')
    for needle, folded in blind[:limit]:
        samples = []
        for path, plain, _ in corpus:
            spans = folded_spans(needle, plain)
            if spans:
                samples.extend(f'{path}: «{s}»' for s in spans[:2])
            if len(samples) >= 2:
                break
        print(f'\n«{needle}»  raw 0 · folded {folded}')
        for s in samples:
            print(f'    {s}')
    if len(blind) > limit:
        print(f'\n... و{len(blind) - limit} عبارة أخرى')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='بحث مقاوم للتشويه — تقرير فقط، لا يحذف ولا يمنع نشرًا.')
    ap.add_argument('--needle', action='append', default=[], help='عبارة للبحث عنها (تتكرر)')
    ap.add_argument('--needle-file', help='ملف فيه عبارة في كل سطر')
    ap.add_argument('--path', action='append', default=[], help='نمط ملفات (يتكرر)، الافتراضي data/kings/*.json و kings/*/index.html')
    ap.add_argument('--audit', action='store_true', help='قياس عمى البحث على الشجرة كلها')
    ap.add_argument('--quiet', action='store_true', help='السطر الأول فقط')
    ap.add_argument('--limit', type=int, default=40, help='أقصى عدد تفاصيل في --audit')
    ap.add_argument('--corpus-dir', help='مجلد نصوص المصادر (*.txt) ليُضاف إلى ما يُبحث فيه')
    args = ap.parse_args(argv)

    patterns = tuple(args.path) or DEFAULT_PATHS

    if args.audit:
        return cmd_audit(patterns, limit=args.limit, corpus_dir=args.corpus_dir)

    needles = list(args.needle)
    if args.needle_file:
        with open(args.needle_file, encoding='utf-8') as fh:
            needles += [ln.strip() for ln in fh if ln.strip()]
    if not needles:
        ap.error('محتاج --needle أو --needle-file أو --audit')
    return cmd_needle(needles, patterns, quiet=args.quiet)


if __name__ == '__main__':
    sys.exit(main())
