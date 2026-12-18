#!/usr/bin/env python3
"""مزامنة أرقام الصفحات في المتن مع الداتا — تغيير مولَّد، مش تعديل يدوي.

القاعدة اللي اتقررت 17/12: **الداتا هي الحقيقة في أرقام الصفحات**، لأن الرقم اللي فيها
اتقرأ على صورة الصفحة المطبوعة، والصفحة اتبنت بترقيم ملف PDF (فرق ١٥ في نسخة صالح).

السكربت بيمشي قسمًا بقسم: بيقرا ترتيب (صN) في الصفحة وترتيبها في الداتا، ولو العددين
متساويين بيستبدل الرقم في مكانه بالرقم اللي في الداتا. وبيستبدل **بس** اللي فرقه ١٥،
لأن الفروق التانية مش أصل واحد ولازم تتقرا على الصورة واحدة واحدة.

  python3 build/sync_page_numbers.py --dry-run
  python3 build/sync_page_numbers.py --apply
"""
import difflib, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = '٠١٢٣٤٥٦٧٨٩'
SAFE_DELTA = 15
# الصفحة بتحط الرقم اللاتيني جوّه <span dir="ltr">، فالمطابقة لازم تعدّي الوسوم
# وتقف على الرقم نفسه عشان نستبدله لوحده ونسيب الوسم مكانه.
PAGENUM = re.compile(r'\(ص\s*(?:<[^>]+>\s*)*([0-9٠-٩]+)')
# الحارس: جوّه القسم الواحد، الترتيب هو ترتيب القراءة. فلو كل الفروق في القسم
# إزاحة واحدة (±١٥)، فالمزاوجة بالموقع مضمونة. لو الفروق مختلفة، القسم بيتحول
# للمراجعة بالصورة، لأن اختلاف الفروق معناه إن فيه رقم مش في مكانه.


def plain(t):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).strip()


def ctx_ok(page_ctx, data_ctx):
    a, b = plain(page_ctx)[-CTX:], plain(data_ctx)[-CTX:]
    return difflib.SequenceMatcher(None, a, b).ratio() >= CTX_RATIO


def to_ascii(t):
    return ''.join(str(AR.index(c)) if c in AR else c for c in t)


def style(num, like):
    """نفس شكل الرقم الأصلي: عربي-هندي لو الأصلي كده، لاتيني لو كده."""
    if any(c in AR for c in like):
        return ''.join(AR[int(c)] for c in num)
    return num


def sections_raw(html):
    """(id, start, end) لحدود كل قسم في الـHTML الخام."""
    out = []
    for m in re.finditer(r'<details class="acc pa-sec" id="([^"]+)"[^>]*>(.*?)</details>', html, re.S):
        out.append((m.group(1), m.start(), m.end()))
    for i, m in enumerate(re.finditer(r'<div class="kp-sec">(.*?)(?=<div class="kp-sec">|</section>|$)', html, re.S)):
        out.append(('kp%d' % i, m.start(), m.end()))
    return out


def plan_for(slug, html, data):
    """قائمة (start, end, new_text, old_num, new_num) للتغييرات الآمنة، وقائمة المتغيّرة."""
    secs = data if isinstance(data, list) else data.get('sections') or []
    edits, variable, unpaired, order = [], [], [], []
    for sid, s, e in sections_raw(html):
        chunk = html[s:e]
        page_nums = [(m.start(1), m.end(1), m.group(1), '') for m in PAGENUM.finditer(chunk)]
        dt = []
        sec = next((x for x in secs if isinstance(x, dict) and x.get('id') == sid), None)
        if sec is None:
            continue
        for p in sec.get('paragraphs') or []:
            t = p.get('text') or ''
            for m in PAGENUM.finditer(t):
                dt.append((m.group(1), ''))
        if not page_nums and not dt:
            continue
        if len(page_nums) != len(dt):
            unpaired.append((slug, sid, len(page_nums), len(dt)))
            continue
        pairs = []
        for (a, b, raw, _pctx), (dnum, dctx) in zip(page_nums, dt):
            pnum, dnum = to_ascii(raw), to_ascii(dnum)
            if pnum == dnum:
                continue
            pairs.append((a, b, raw, pnum, dnum, int(dnum) - int(pnum)))
        deltas = {p[5] for p in pairs}
        if not deltas:
            continue
        if deltas <= {SAFE_DELTA} or deltas <= {-SAFE_DELTA}:
            for a, b, raw, pnum, dnum, _d in pairs:
                edits.append((s + a, s + b, style(dnum, raw), pnum, dnum))
        else:
            for a, b, raw, pnum, dnum, d in pairs:
                variable.append((slug, sid, pnum, dnum, d))
    return edits, variable, unpaired, order


def main(argv):
    apply_ = '--apply' in argv
    total = 0
    variable, unpaired, order = [], [], []
    for path in sorted(glob.glob(os.path.join(ROOT, 'kings/*/index.html'))):
        slug = os.path.basename(os.path.dirname(path))
        dp = os.path.join(ROOT, 'data/kings/%s.json' % slug)
        if not os.path.exists(dp):
            continue
        html = open(path, encoding='utf-8').read()
        data = json.load(open(dp, encoding='utf-8'))
        edits, var, unp, ordr = plan_for(slug, html, data)
        variable += var
        unpaired += unp
        order += ordr
        if not edits:
            continue
        total += len(edits)
        for _, _, _, a, b in edits:
            print('  %-24s (ص%s) -> (ص%s)' % (slug, a, b))
        if apply_:
            for start, end, new, _, _ in sorted(edits, reverse=True):
                html = html[:start] + new + html[end:]
            open(path, 'w', encoding='utf-8').write(html)
    print('%s: %d number(s) synced from the data' % ('APPLIED' if apply_ else 'DRY RUN', total))
    print('variable (read on the image one by one): %d' % len(variable))
    for r in variable:
        print('  VAR %-24s %-5s page=%-6s data=%-6s delta=%+d' % r)
    print('sections whose page/data counts differ (cannot pair): %d' % len(unpaired))
    for r in unpaired:
        print('  UNP %-24s %-5s page=%d data=%d' % r)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
