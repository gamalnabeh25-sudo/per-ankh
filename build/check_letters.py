#!/usr/bin/env python3
"""Fail on a Persian or Urdu letter where an Arabic letter belongs.

`ی` (U+06CC) is not `ي` (U+064A) and `ک` (U+06A9) is not `ك` (U+0643): different
codepoints that look almost the same on the page. Both were sitting in the data
before this guard existed — 278 `ی` and 8 `ک` in nine files, 131 of the `ی` in a
single king's file — and they cost three things:

  * search: a reader typing `ي` never matches a word stored with `ی`;
  * the words guard: `الإلهیة` written with `ی` is not recognised as the derived
    form `الإلهية`, so it was counted as the banned word;
  * the font: a face that carries Arabic may not carry the Persian block, and a
    missing glyph is invisible to every other check here.

Two tiers, because the letters are not one thing:

  FAIL  ی ے ک ہ ۃ ھ ۀ ە — Arabic-block lookalikes with no legitimate use in this
        text. Any hit is a typo, so a hit stops the deploy.
  WARN  پ چ ژ گ — Persian letters, but this site uses them for the /p/ and /tʃ/
        of a transliterated name (خپر كا رع، أپپي، ليپسيوس، سواچنرع). Whether the
        scheme should change is the owner's call, not a character fix, so these
        are reported and counted, never failed.

    python3 build/check_letters.py               # the whole repo
    python3 build/check_letters.py PATH [...]    # files or directories
    python3 build/check_letters.py --self-test   # prove the guard can fail
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SELF = os.path.abspath(__file__)
SKIP_DIRS = {'assets', 'audio', 'node_modules', '.git', 'supabase'}
EXTS = ('.json', '.html', '.md', '.js', '.css', '.txt')

# lookalikes that are always a typo here
FAIL = {
    '\u06cc': ('ی', 'ي'), '\u06d2': ('ے', 'ي'), '\u06a9': ('ک', 'ك'),
    '\u06c1': ('ہ', 'ه'), '\u06c3': ('ۃ', 'ة'), '\u06be': ('ھ', 'ه'),
    '\u06c0': ('ۀ', 'ه'), '\u06d5': ('ە', 'ه'),
}
# Persian letters this text uses on purpose in transliteration: report only.
# WARN: حروف نقل الأسماء الأجنبية — مش خطأ، متحوّلهاش تلقائيًا.
# «أپپي» و«خپر كا رع» و«ليپسيوس»: الحرف هنا بيأدّي صوتًا مش موجود في العربية،
# وتحويله إلى «ب» بيغيّر الاسم نفسه. الرقم يُقرأ، وما يُصلَّحش.
WARN = {
    '\u067e': ('پ', 'ب'), '\u0686': ('چ', 'ج'), '\u0698': ('ژ', 'ز'),
    '\u06af': ('گ', 'ك'),
}


# كلمات عادية اتبدّل فيها حرف بحرف يشبهه: ث↔س · ح↔س · ن↔ب … التبديل ميكانيكي
# (لوحة مفاتيح أو OCR)، والكلمة عادية، فالإصلاح مؤكد ومش محتاج سؤال.
# القاعدة اللي بتحكم: **الحرف في كلمة عادية = تبديل ميكانيكي يتصلّح. الحرف في اسم
# علم = وقف، لأن الاسم بيتكتب زي ما صاحبه كتبه.** فمفيش اسم علم في القايمة دي أبدًا.
# القايمة بتكبر مع كل حالة تلقى على الحيّة؛ وكل حالة بتتسجل بالدليل (الصفحة اللي كانت فيها).
SWAPS = {
    'تمثاح': 'تمساح',   # beliefs/maat-judgement m4 — 17/12، الحرف في كلمة عادية
}


def scan_swaps(text):
    return [(bad, i) for bad in SWAPS for i in [text.find(bad)] if i != -1]


def scan(text, table):
    return [(ch, i) for i, ch in enumerate(text) if ch in table]


def read(path):
    try:
        return open(path, encoding='utf-8', errors='ignore').read()
    except OSError:
        return ''


def targets(args):
    if args:
        for a in args:
            if os.path.isdir(a):
                for ext in EXTS:
                    for p in glob.glob(os.path.join(a, '**', '*' + ext), recursive=True):
                        if not SKIP_DIRS & set(os.path.relpath(p, ROOT).split(os.sep)):
                            yield p
            else:
                yield a
        return
    for ext in EXTS:
        for p in glob.glob(os.path.join(ROOT, '**', '*' + ext), recursive=True):
            if os.path.abspath(p) == SELF:
                continue
            if not SKIP_DIRS & set(os.path.relpath(p, ROOT).split(os.sep)):
                yield p


def context(text, i, span=28):
    return text[max(0, i - span):i + span].replace('\n', ' ')


def self_test():
    """The guard must fail on the letter and pass without it, on text and on a file."""
    ok = True
    bad = 'مجلة کلية الآثار، الأم الإلهیة'
    good = 'مجلة كلية الآثار، الأم الإلهية'
    if len(scan(bad, FAIL)) != 2:
        print('SELF-TEST FAIL: two lookalike letters in the sample, found %d' % len(scan(bad, FAIL)))
        ok = False
    if scan(good, FAIL):
        print('SELF-TEST FAIL: the clean sample reported a hit')
        ok = False
    if len(scan(bad, WARN)) != 0:
        print('SELF-TEST FAIL: the sample carries a Persian letter it should not')
        ok = False
    if not scan_swaps('وحش برأس تمثاح ومقدّمي كلب'):
        print('SELF-TEST FAIL: a swapped letter in an ordinary word was not caught')
        ok = False
    if scan_swaps('وحش برأس تمساح ومقدّمي كلب'):
        print('SELF-TEST FAIL: the correct word was reported as a swap')
        ok = False
    if not scan('خپر كا رع', WARN):
        print('SELF-TEST FAIL: a deliberate transliteration letter was not reported')
        ok = False
    tmp = os.path.join(ROOT, '.self-test-letters.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write('<p>%s</p>' % bad)
    try:
        if not scan(read(tmp), FAIL):
            print('SELF-TEST FAIL: a file carrying ی was reported clean')
            ok = False
    finally:
        os.remove(tmp)
    print('self-test: %s' % ('ok' if ok else 'failed'))
    return 0 if ok else 1


def run(argv=None):
    argv = list(argv or [])
    if '--self-test' in argv:
        return self_test()
    paths = [a for a in argv if not a.startswith('--')]
    scanned = fails = warn_total = 0
    fail_files = warn_files = 0
    for p in sorted(targets(paths)):
        text = read(p)
        if not text:
            continue
        scanned += 1
        rel = os.path.relpath(p, ROOT)
        hits = scan(text, FAIL)
        if hits:
            fail_files += 1
            fails += len(hits)
            kinds = {}
            for ch, _ in hits:
                kinds[ch] = kinds.get(ch, 0) + 1
            desc = ' '.join('%s×%d→%s' % (FAIL[c][0], n, FAIL[c][1]) for c, n in kinds.items())
            print('FAIL %-50s %s  %s' % (rel, desc, context(text, hits[0][1])))
        sw = scan_swaps(text)
        if sw:
            fail_files += 1
            fails += len(sw)
            print('FAIL %-50s %s  %s' % (rel, ' '.join('%s→%s' % (b, SWAPS[b]) for b, _ in sw),
                                         context(text, sw[0][1])))
        wh = scan(text, WARN)
        if wh:
            warn_files += 1
            warn_total += len(wh)
            kinds = {}
            for ch, _ in wh:
                kinds[ch] = kinds.get(ch, 0) + 1
            desc = ' '.join('%s×%d' % (WARN[c][0], n) for c, n in kinds.items())
            print('WARN %-50s %s  %s' % (rel, desc, context(text, wh[0][1])))
    print('letters guard: %d files scanned · %d files with a lookalike letter (%d occurrences) · '
          '%d files with a Persian letter (%d occurrences, reported not failed)'
          % (scanned, fail_files, fails, warn_files, warn_total))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(run(sys.argv[1:]))
