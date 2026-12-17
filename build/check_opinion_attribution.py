#!/usr/bin/env python3
"""The attribution line and the opinion blocks must appear on the same pages, both ways.

The line «كل رأي في هذه الصفحة منسوب إلى صاحبه بالاسم» is a condition, not boilerplate:
it belongs on a page that carries attributed opinions and nowhere else. A page with
opinions and no line leaves the reader to guess who said what; a page with the line and
no opinions promises something it does not show.

  python3 build/check_opinion_attribution.py            # report both directions
  python3 build/check_opinion_attribution.py --list     # one line per page
  python3 build/check_opinion_attribution.py --selftest # the two directions must fail

Exit 1 when either direction has a page.
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINE = 'كل رأي في هذه الصفحة منسوب إلى صاحبه بالاسم'

SPEAKERS = ['سليم حسن', 'عبد الحليم نور الدين', 'نور الدين', 'عبد العزيز صالح',
            'زاهي حواس', 'عبد الرحمن الرافعي', 'أحمد فخري', 'مارك لينر', 'تاليه',
            'أوكونور', 'بتري', 'صالح', 'حواس', 'فخري', 'لينر', 'شولمان', 'باينز',
            'ماكنمارا', 'إبسكو', 'يوركو', 'بريتانيكا', 'دائرة المعارف البريطانية']
VERBS = ['يقول', 'يذكر', 'يرى', 'ينقل', 'تقول', 'تذكر', 'ويقول', 'ويذكر', 'ويرى',
         'وينقل', 'وتقول', 'وتذكر', 'ويضيف', 'وتضيف']
OPINION = re.compile(r'(?:%s)\s+(?:%s)' % ('|'.join(sorted(VERBS, key=len, reverse=True)),
                                          '|'.join(map(re.escape, sorted(SPEAKERS, key=len, reverse=True)))))


def body_text(path):
    raw = open(path, encoding='utf-8').read()
    raw = re.sub(r'<script.*?</script>', ' ', raw, flags=re.S)
    raw = re.sub(r'<style.*?</style>', ' ', raw, flags=re.S)
    raw = re.sub(r'<aside[^>]*class="abt".*?</aside>', ' ', raw, flags=re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', raw))


def scan(root=ROOT):
    rows = []
    for path in sorted(glob.glob(os.path.join(root, '**/index.html'), recursive=True)):
        if 'node_modules' in path:
            continue
        t = body_text(path)
        # «قسم آراء» = قسم معرّفه views، أو قسم عنوانه فيه «آراء». شارة «محل خلاف»
        # مش قسم آراء: هي إعلان خلاف داخل قسم محتوى، ومكان النسبة فيها المتن نفسه.
        raw = open(path, encoding='utf-8').read()
        has_op = ('id="views"' in raw
                  or bool(re.search(r'(pa-sec-t|kp-t)">[^<]*آراء', raw)))
        has_line = LINE in t
        if has_op != has_line:
            rows.append((os.path.relpath(path, root),
                         'ناقص السطر' if has_op else 'السطر بلا آراء'))
    return rows


def main(argv):
    if '--selftest' in argv:
        return selftest()
    rows = scan()
    missing = [r for r in rows if r[1] == 'ناقص السطر']
    extra = [r for r in rows if r[1] == 'السطر بلا آراء']
    print('pages with opinions and no attribution line: %d' % len(missing))
    print('pages with the line and no attributed opinion: %d' % len(extra))
    if '--list' in argv:
        for p, why in rows:
            print('  %-70s %s' % (p, why))
    return 1 if rows else 0


def selftest():
    """Both directions, on text this file builds itself: the gate must fire on each."""
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, 'a'))
        open(os.path.join(d, 'a', 'index.html'), 'w', encoding='utf-8').write(
            '<details class="acc pa-sec" id="views"><p>آراء.</p></details>')   # قسم آراء بلا سطر
        os.makedirs(os.path.join(d, 'b'))
        open(os.path.join(d, 'b', 'index.html'), 'w', encoding='utf-8').write(
            '<p>%s</p><p>نص بلا آراء.</p>' % LINE)               # سطر بلا آراء
        os.makedirs(os.path.join(d, 'c'))
        open(os.path.join(d, 'c', 'index.html'), 'w', encoding='utf-8').write(
            '<details class="acc pa-sec" id="views"><p>آراء.</p><div class="flag">%s</div></details>' % LINE)  # سليم
        rows = scan(d)
        got = sorted((os.path.basename(os.path.dirname(p)), why) for p, why in rows)
        want = [('a', 'ناقص السطر'), ('b', 'السطر بلا آراء')]
        if got != want:
            ok = False
            print('FAIL selftest: expected %r, got %r' % (want, got))
        else:
            print('PASS selftest: the two directions fire, the complete page is silent')
    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
