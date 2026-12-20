#!/usr/bin/env python3
"""Two sections on one page saying the same thing: a list to read, never an automatic cut.

The owner's rule: two similar sections can be intended (a claim and its rebuttal), so this
gate prints pairs and removes nothing.

Measure: for each pair of sections on a page, how much of the SHORTER section is already
said in the longer one. A sentence counts as said when a sentence in the other section
matches it at SENTENCE_RATIO or better. The pair is reported when that share reaches
--threshold, so the threshold is the share of the shorter section that adds nothing.

  python3 build/check_duplicate_sections.py                 # pairs at 0.80 and above
  python3 build/check_duplicate_sections.py --threshold 0.5 # widen the net
  python3 build/check_duplicate_sections.py --selftest      # the measure itself must work
"""
import difflib, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SENTENCE_RATIO = 0.80
MIN_SENTENCES = 3          # قسم من جملتين مش كفاية للحكم عليه


# جمل الجهاز: علامات إحالة لوحدها، أو نص زر/مشغّل. مش محتوى، ومش تكرار محتوى.
DEVICE = re.compile(r'^[\[\]\w\s.،]{0,40}$|التعليق الصوتي|استمع|اضغط|اختبر نفسك|قريبًا|فتح المصدر|أضف صور|بلا مصدر \(|^\(?\s*قسم ما لا نعرفه|^\[\d+\]')


# أزواج مقررة بيد المالك: التكرار فيها مقصود، فبتتستثنى من العدّ ويبقى سببها مكتوب.
# الرقم اللي بتطبعه البوابة معناه «غير مفسَّر»، مش «مفيش».
KEPT = {
    ('kings/041-mntwhtb-althany/index.html', 's2', 's8'):
        'نفس مقطع صالح بيبني التوحيد في s2 والشهرة في s8 — قرار المالك 17/12: يفضل في الاتنين',
    ('kings/017-hwny/index.html', 's2', 's4'):
        'نفس ورقة سليم حسن: موضوع القسم في s4، ودليل على قلة آثاره في s2 — قرار المالك 17/12',
    ('kings/040-entf-althalth/index.html', 's1', 's2'):
        'قائمة نور الدين: الاسم الحوري ومدة الحكم في s1، والتعارض مع سليم حسن في s2 — قرار المالك 17/12',
    ('kings/075-sabtah/index.html', 's4', 's14'):
        '٨ من ٩ جمل جديدة، والتشابه ٠٫١٢٩، والجملة المشتركة افتتاحية فقط — قياس 17/12',
    ('kings/037-qa-ka-ra-eby/index.html', 's2', 's3'):
        'مقطع صالح: تأريخ الفترة في s2، ودليل إن القائمة الورقية بلا سند أثري في s3 — قرار المالك 17/12',
    ('kings/052-swbk-htb-alraba/index.html', 's1', 's5'):
        'جملة سليم حسن: سطر خلاصة في s1، وموضوع القسم مع الاستدراك في s5 — قرار المالك 17/12 (s1 متتقصّرش)',
    ('kings/150-amyrtayws/index.html', 's5', 's8'):
        'جملة نفريتيس: إنهاء عهد أميرتايوس في s5، ومعاها استنتاج التعاصر في s8 — قرار المالك 17/12',
}


BADGE = re.compile(r'^(?:\s*(?:\[\w+\]|محل خلاف|موثّق|لم يُتحقق منه|بلا مصدر|التعليق الصوتي قريبًا|استمع لهذا القسم صوت اصطناعي))*\s*')


def strip_markers(sentence):
    """يشيل علامات الإحالة والشارات من أول الجملة، ويسيب نصها."""
    return BADGE.sub('', sentence).strip()


def is_device(sentence):
    core = strip_markers(sentence)
    return bool(DEVICE.match(core)) or len(re.findall(r'[\u0621-\u064a]', core)) < 6


def sentences(text):
    return [x.strip() for x in re.split(r'(?<=[.؟!])\s+', text) if len(x.strip()) > 15]


def section_texts(page_html):
    out = []
    for m in re.finditer(r'<details class="acc pa-sec" id="([^"]+)"[^>]*>(.*?)</details>', page_html, re.S):
        title = re.search(r'pa-sec-t">([^<]*)', m.group(2))
        body = re.sub(r'<summary.*?</summary>', ' ', m.group(2), flags=re.S)
        body = re.sub(r'<[^>]+>', ' ', body)
        out.append((m.group(1), title.group(1) if title else '', re.sub(r'\s+', ' ', body).strip()))
    for i, m in enumerate(re.finditer(r'<div class="kp-sec">(.*?)(?=<div class="kp-sec">|</section>|$)', page_html, re.S)):
        title = re.search(r'kp-t">([^<]*)', m.group(1))
        body = re.sub(r'<[^>]+>', ' ', m.group(1))
        out.append(('kp%d' % i, title.group(1) if title else '', re.sub(r'\s+', ' ', body).strip()))
    return out


def said_in(sentence, others):
    return any(difflib.SequenceMatcher(None, sentence, o).ratio() >= SENTENCE_RATIO for o in others)


def share_said(a, b):
    """كم من الأقصر مذكور في الأطول."""
    sa, sb = sentences(a), sentences(b)
    short, long_ = (sa, sb) if len(sa) <= len(sb) else (sb, sa)
    if len(short) < MIN_SENTENCES:
        return None
    return sum(1 for s in short if said_in(s, long_)) / len(short)


def scan(root=ROOT):
    rows = []
    for path in sorted(glob.glob(os.path.join(root, '**/index.html'), recursive=True)):
        if 'node_modules' in path:
            continue
        secs = section_texts(open(path, encoding='utf-8').read())
        toks = [set(re.findall(r'[\u0621-\u064a]+', x[2])) for x in secs]
        for i in range(len(secs)):
            for j in range(i + 1, len(secs)):
                # فلتر رخيص الأول: تقاطع كلمات الأقسام. دونه مفيش داعي للمقارنة جملة بجملة.
                if not toks[i] or not toks[j]:
                    continue
                jac = len(toks[i] & toks[j]) / len(toks[i] | toks[j])
                if jac < 0.30:
                    continue
                sh = share_said(secs[i][2], secs[j][2])
                if sh is None:
                    continue
                rows.append((os.path.relpath(path, root), secs[i][0], secs[i][1],
                             secs[j][0], secs[j][1], sh))
    return rows


def shared_sentences(secs):
    """(i, j, sentence) لكل جملة محتوى بتتكرر في قسمين — بعد استبعاد جمل الجهاز."""
    out = []
    for i in range(len(secs)):
        for j in range(i + 1, len(secs)):
            sa = [x for x in sentences(secs[i][2]) if not is_device(x)]
            sb = [x for x in sentences(secs[j][2]) if not is_device(x)]
            if len(sa) < MIN_SENTENCES or len(sb) < MIN_SENTENCES:
                continue
            for y in sb:
                cy = strip_markers(y)
                if any(difflib.SequenceMatcher(None, cy, strip_markers(x)).ratio() >= SENTENCE_RATIO for x in sa):
                    out.append((i, j, cy))
    return out


def baseline_keys(path):
    """The pairs and sentences already counted, one line each, as the gate prints them."""
    out = set()
    if not path or not os.path.exists(path):
        return out
    for line in open(path, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if line:
            out.add(line)
    return out


def key_of(*parts):
    return ' | '.join(str(p) for p in parts)


def main(argv):
    if '--selftest' in argv:
        return selftest()
    th = float(argv[argv.index('--threshold') + 1]) if '--threshold' in argv else 0.80
    base_path = argv[argv.index('--baseline') + 1] if '--baseline' in argv else None
    strict = '--strict-baseline' in argv
    rows = [r for r in scan() if r[5] >= th]
    rows.sort(key=lambda r: -r[5])
    pages = len({r[0] for r in rows})
    print('pairs at or above %.2f: %d on %d page(s)' % (th, len(rows), pages))
    for r in rows[:40]:
        print('  %.2f  %s  %s (%s)  ×  %s (%s)' % (r[5], r[0], r[1], r[2][:28], r[3], r[4][:28]))
    # الجمل المشتركة بين الأقسام: نفس الجملة في قسمين، بعد استبعاد جمل الجهاز.
    sh = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**/index.html'), recursive=True)):
        if 'node_modules' in path:
            continue
        secs = section_texts(open(path, encoding='utf-8').read())
        rel = os.path.relpath(path, ROOT)
        for i, j, sentence in shared_sentences(secs):
            key = (rel, secs[i][0], secs[j][0])
            if key in KEPT or (rel, secs[j][0], secs[i][0]) in KEPT:
                continue
            sh.append((rel, secs[i][0], secs[j][0], sentence))
    print('shared content sentences between two sections of one page: %d on %d page(s)'
          % (len(sh), len({x[0] for x in sh})))
    print('kept by decision (not counted): %d' % len(KEPT))

    # A pair the owner decided to keep is named in KEPT above and never counted. Everything
    # else is either new tonight or a debt with a line in the baseline. Without the baseline
    # this gate printed its findings and returned 0 whatever they were, so the `|| exit 1` in
    # publish.sh guarded nothing: a report wearing a gate's clothes.
    keys = {key_of(r[0], r[1], r[2], r[3][:60]) for r in sh}
    keys |= {key_of('pair', r[0], r[1], r[3]) for r in rows}
    base = baseline_keys(base_path)
    new = sorted(keys - base) if base_path else sorted(keys)
    stale = sorted(base - keys) if (base_path and strict) else []
    for r in sh:
        k = key_of(r[0], r[1], r[2], r[3][:60])
        if k in new:
            print('  NEW  %s  %s × %s  | %s' % (r[0], r[1], r[2], r[3][:110]))
    for k in stale:
        print('  STALE %s' % k[:140])
    print('duplicate sections guard: %d new · %d on the list · %d stale'
          % (len(new), len(base), len(stale)))
    if not base_path:
        print('duplicate sections guard: no --baseline given, so every finding counts as new. '
              'Pass --baseline build/known_duplicate_sections.txt.')
    return 1 if (new or stale) else 0


def selftest():
    ok = True
    a = 'لا نعرف من الآثار موظفًا يحمل لقب الوزير في عهد هذا الملك. وقد دُفن باي في وادي الملوك. وهذه أعلى صورة يبلغها موظف.'
    b = 'لا نعرف من الآثار موظفًا يحمل لقب الوزير في عهد هذا الملك. وقد دُفن باي في وادي الملوك. وهذه أعلى صورة يبلغها موظف.'
    c = 'الحجر الجيري هو مادة البناء الأساسية في هذه المقبرة. والنقوش تغطي الجدران الداخلية كلها. والسقف مبني على شكل جمالون.'
    if share_said(a, b) != 1.0:
        ok = False; print('FAIL: نص مطابق لازم يطلع 1.00، طلع %r' % share_said(a, b))
    if (share_said(a, c) or 0) > 0.0:
        ok = False; print('FAIL: نصين مختلفين لازم يطلعوا 0.00، طلع %r' % share_said(a, c))
    # قسم من جملتين ميتحكمش عليه
    if share_said('جملة واحدة طويلة هنا تُكتب لتجاوز الحد الأدنى للطول.', 'جملة واحدة طويلة هنا تُكتب لتجاوز الحد الأدنى للطول.') is not None:
        ok = False; print('FAIL: قسم أقل من %d جمل لازم يترجع None' % MIN_SENTENCES)
    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
