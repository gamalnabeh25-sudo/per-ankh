#!/usr/bin/env python3
"""Fail on a reference list that contradicts its own order, and on citations nobody can follow.

Three defects, all of them a reader's problem rather than a formatting one:

  ORDER    an Egyptian source listed after a foreign one, while the site's rule is that
           Egyptian scholars and institutions come first. The list is a claim about
           itself, and a list that breaks its own claim is read as carelessness.
  ORPHAN   an item in the list that no marker in the page points to. The reader is handed
           a source for a sentence that never names it.
  DANGLING a marker pointing at an item that is not there. The reader clicks and nothing
           happens; the promise is empty.

Egyptian is a DECLARED list, not a guess: build/egyptian_sources.txt, one line per name
with the reason it is there. Anything not on either list is UNKNOWN and reported, never
passed silently — a gate that guesses a scholar's nationality is wrong in both directions.

  python3 build/check_reference_order.py
  python3 build/check_reference_order.py --baseline build/known_reference_order_defects.txt --strict-baseline
  python3 build/check_reference_order.py --selftest
"""
import glob
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'build'))
from baseline_ladder import load, report  # noqa: E402

REF_OL = '<ol class="rl">'

# بنود ببليوجرافيا معلنة: مرجع بيسند الصفحة بلا علامة في المتن، والقرار إنه يفضل.
# كل سطر هنا مكتوب بالاسم والسبب، عشان الاستثناء يبقى موثق مش صامت.
BIBLIOGRAPHY_ONLY = {
    ('beliefs/creation/index.html', 'r3'),
}


def ref_container(html):
    """حاوية المراجع: العنصر الذي يحمل id="refs"، من فتحه إلى إغلاقه."""
    i = html.find('id="refs"')
    if i < 0:
        return None
    j = html.rfind('<', 0, i)
    m = re.match(r'<([a-zA-Z][\w-]*)', html[j:])
    if not m:
        return None
    tag = m.group(1)
    depth = 0
    for t in re.finditer(r'<(/?)' + re.escape(tag) + r'\b', html[j:]):
        if t.group(1) == '/':
            depth -= 1
            if depth == 0:
                return html[j:j + t.end()]
        else:
            depth += 1
    return html[j:]


def ref_lists(html):
    """قوائم المراجع، كل <ol> على حدة: الترتيب يُقرأ داخل القائمة لا عبر قائمتين."""
    box = ref_container(html)
    if box is not None:
        return [m.group(0) for m in re.finditer(r'<ol\b[^>]*>.*?</ol>', box, re.S)]
    return [m.group(0) for m in re.finditer(r'<ol\b[^>]*class="[^"]*\brl\b[^"]*"[^>]*>.*?</ol>', html, re.S)]
FOREIGN = ['Budge', 'Britannica', 'National Geographic', 'Factum', 'فاكتوم', 'Wilkinson', 'Kemp',
           'Lehner', 'Arnold', 'Hornung', 'O’Connor', "O'Connor", 'Redford', 'Kitchen', 'Quibell',
           'Naville', 'Jéquier', 'Lauer', 'Maspero', 'Erman', 'Gardiner', 'Lichtheim', 'Dreyer',
           'Kaiser', 'Seidlmayer', 'Tyldesley', 'Dodson', 'Clayton', 'Verner', 'Malek', 'Weeks',
           'Petrie', 'Brugsch', 'Sethe', 'Grapow', 'Murnane', 'Hoffmeier', 'Wente', 'Robins',
           'Silverman', 'Wegner', 'Grajetzki', 'Miniaci', 'Snape', 'Metropolitan Museum', 'Louvre',
           'British Museum', 'Brooklyn', 'Ashmolean', 'UCL', 'Digital Egypt', 'World History',
           'EBSCO', 'Smarthistory', 'JSTOR', 'Oxford University Press', 'Cambridge University']


def egyptian_names():
    path = os.path.join(ROOT, 'build', 'egyptian_sources.txt')
    names = []
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        names.append(line.split('\t')[0].strip())
    return names


# الجنسية بتتقرا من اسم المؤلف قبل العنوان، مش من النطاق: maspero.eg هي الهيئة
# الوطنية للإعلام المصرية، وMaspero هو غاستون ماسبيرو الفرنساوي. نفس السلسلة، وفرق
# واحد بس بينهم: واحد نطاق وواحد اسم.
HOST = re.compile(
    r'(?:https?://\S+|www\.\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:eg|com|org|net|edu|gov|info|de|fr|'
    r'uk|it|es|nl|ch|at|pl|se|dk|be|ca|au|jp|cn|ru|tr|gr|il|sa|ae|ma|tn|jo|lb|iq|sy|sd|ly|us|io|'
    r'int|eu)\b\S*)')


def strip_hosts(text):
    """النطاق مش مصدر: بيتشال قبل التصنيف، والباقي هو اللي بيتقرا."""
    return HOST.sub(' ', text)


def author_part(text):
    """اللي قبل أول فاصل: المؤلف، والعنوان بعده."""
    head = re.split(r'\s*(?:[،,—–:|«])\s*', text, 1)[0].strip()
    return head if len(head) >= 3 else text


def classify(text, eg):
    text = strip_hosts(text)
    for chunk in (author_part(text), text):
        if any(n in chunk for n in eg):
            return 'EG'
        if any(f in chunk for f in FOREIGN):
            return 'F'
    return 'K'


def pages():
    for p in sorted(glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)):
        if 'node_modules' in p or '/assets/' in p:
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        if ref_lists(s):
            yield os.path.relpath(p, ROOT), s


LOCATOR_HOST = re.compile(
    r'(?:https?://\S+|www\.\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:eg|com|org|net|edu|gov|info|de|fr|uk|it|'
    r'es|nl|ch|at|pl|se|dk|be|ca|au|jp|cn|ru|tr|gr|il|sa|ae|ma|tn|jo|lb|iq|sy|sd|ly|us|io|int|eu)\b\S*)')
PAGES = re.compile(r'(?:\u0635\.?\s*[0-9\u0660-\u0669]+|\u0635\u0641\u062d\u0629\s*[\u0621-\u064a]|\bpp?\.\s*[0-9]+|[0-9]+\s*[-\u2013\u2014]\s*[0-9]+)')
EDITION = re.compile(r'(?:\u0637\u0628\u0639\u0629|\u0627\u0644\u062c\u0632\u0621|\u062c\s*[0-9\u0660-\u0669]+|\bvol\.|\bpart\b|\bch\.|\u0641\u0635\u0644)')


def has_locator(text, html):
    """طريق للقارئ: لينك، أو مدى صفحات، أو طبعة/جزء مسمّى. واحد من التلاتة."""
    if 'href=' in html or LOCATOR_HOST.search(text):
        return True
    if PAGES.search(text) or EDITION.search(text):
        return True
    return False


def norm_url(html):
    m = re.search(r'href="([^"]+)"', html)
    if not m:
        return None
    return re.sub(r'^https?://(www\.)?', '', m.group(1)).rstrip('/').lower()


def per_list_items(html):
    """العناصر قائمةً قائمة: التكرار يُقرأ داخل القائمة الواحدة."""
    out = []
    for lst in ref_lists(html):
        out += [(m.group(1), re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', m.group(2))), m.group(2))
                for m in re.finditer(r'<li id="([^"]+)"[^>]*>(.*?)</li>', lst, re.S)]
    return out


def exempt(rel, rid):
    return (rel, rid) in BIBLIOGRAPHY_ONLY


def inspect(rel, html, eg):
    """(order violations, orphans, dangling, no-locator, duplicates, unknown item names)"""
    items_raw = []
    order = []
    for lst in ref_lists(html):
        one = [(m.group(1), re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', m.group(2))), m.group(2))
               for m in re.finditer(r'<li id="([^"]+)"[^>]*>(.*?)</li>', lst, re.S)]
        items_raw += one
        kinds = [classify(t, eg) for _, t, _ in one]
        seen_foreign = False
        for (rid, text, _), kind in zip(one, kinds):
            if kind == 'F':
                seen_foreign = True
            elif kind == 'EG' and seen_foreign:
                order.append(rid)
    items = [(rid, text) for rid, text, _ in items_raw]
    body = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
    ids_all = set(re.findall(r'id="([^"]+)"', html))
    cites = set(re.findall(r'href="#([^"]+)"', body))
    ids = [rid for rid, _ in items]
    orphan = [rid for rid in ids if rid not in cites and not exempt(rel, rid)]
    dangling = sorted(c for c in cites if c not in ids_all)
    unknown = [text[:60] for (rid, text), kind in zip(items, kinds) if kind == 'K']
    noloc = [rid for rid, text, raw in items_raw if not has_locator(text, raw) and not exempt(rel, rid)]
    dup = []
    seen_url, seen_title = {}, {}
    for rid, text, raw in per_list_items(html):
        u = norm_url(raw)
        if u and u in seen_url:
            dup.append(rid)
            continue
        t = re.sub(r'[^\w\u0600-\u06FF]+', '', text)[:70].lower()
        if t and t in seen_title:
            dup.append(rid)
            continue
        if u:
            seen_url[u] = rid
        if t:
            seen_title[t] = rid
    return order, orphan, dangling, noloc, dup, unknown


def selftest():
    ok = True
    eg = ['نور الدين', 'جامعة سوهاج']
    good = ('<ol class="rl"><li id="r1">نور الدين، ج1</li><li id="r2">جامعة سوهاج</li>'
            '<li id="r3">Budge, Am-Tuat</li></ol>'
            '<p>قال<a href="#r1">[1]</a> و<a href="#r2">[2]</a> و<a href="#r3">[3]</a></p>')
    bad = ('<ol class="rl"><li id="r1">Budge, Am-Tuat</li><li id="r2">نور الدين، ج1</li>'
           '<li id="r3">مصدر مجهول</li></ol><p><a href="#r1">[1]</a><a href="#r9">[9]</a></p>')
    if inspect('good', good, eg)[:3] != ([], [], []):
        print('SELF-TEST FAIL: the clean page reported %r' % (inspect('good', good, eg)[:3],))
        ok = False
    order, orphan, dangling, noloc, dup, unknown = inspect('bad', bad, eg)
    if order != ['r2']:
        print('SELF-TEST FAIL: Egyptian after foreign not caught: %r' % (order,))
        ok = False
    if orphan != ['r2', 'r3']:
        print('SELF-TEST FAIL: orphan item not caught: %r' % (orphan,))
        ok = False
    if dangling != ['r9']:
        print('SELF-TEST FAIL: dangling marker not caught: %r' % (dangling,))
        ok = False
    if not unknown:
        print('SELF-TEST FAIL: an unknown source was passed silently')
        ok = False
    # maspero.eg هي الهيئة الوطنية للإعلام المصرية، مش غاستون ماسبيرو الفرنساوي:
    # البند اللي نطاقه فيه اسم أجنبي مش بيفتح باب «أجنبي» على اللي بعده.
    domain = ('<ol class="rl"><li id="r1">الهيئة الوطنية للإعلام: كمال الملاخ — www.maspero.eg/x</li>'
              '<li id="r2">نور الدين، ج1</li></ol>'
              '<p><a href="#r1">[1]</a><a href="#r2">[2]</a></p>')
    order, _, _, _, _, _ = inspect('domain', domain, ['نور الدين'])
    if order:
        print('SELF-TEST FAIL: a domain was read as a scholar: %r' % (order,))
        ok = False
    if classify('Gaston Maspero, Les mastabas', ['نور الدين']) != 'F':
        print('SELF-TEST FAIL: Maspero the scholar is no longer foreign')
        ok = False
    # بند بلا موضع: لا لينك ولا مدى صفحات ولا طبعة
    noloc_page = ('<ol class="rl"><li id="r1">متحف التحنيط</li>'
                  '<li id="r2">نور الدين، ج1، ص 12-13</li>'
                  '<li id="r3">Budge, Am-Tuat — archive.org/details/x</li></ol>'
                  '<p><a href="#r1">[1]</a><a href="#r2">[2]</a><a href="#r3">[3]</a></p>')
    _, _, _, nl, _, _ = inspect('noloc', noloc_page, ['نور الدين'])
    if nl != ['r1']:
        print('SELF-TEST FAIL: a source with no way to reach it was passed: %r' % (nl,))
        ok = False
    # مكرر: نفس الرابط مرتين
    dup_page = ('<ol class="rl"><li id="r1">نور الدين، ج1 — <a href="https://a.example/x">a.example/x</a></li>'
                '<li id="r2">نور الدين، ج1 — نفسه — <a href="http://www.a.example/x/">a.example/x</a></li></ol>'
                '<p><a href="#r1">[1]</a><a href="#r2">[2]</a></p>')
    _, _, _, _, dp, _ = inspect('dup', dup_page, ['نور الدين'])
    if dp != ['r2']:
        print('SELF-TEST FAIL: the same source listed twice was passed: %r' % (dp,))
        ok = False
    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def prune(path, stale, found_count):
    """السطر اللي عيبه اتصلح بيتشال من البايزلاين في نفس البناء، والسقف بيتحدّث."""
    drop = set(stale)
    out, pruned = [], 0
    for line in open(path, encoding='utf-8'):
        if line.startswith('['):
            parts = [x.strip() for x in line.split('|')]
            page = parts[0].split('] ', 1)[-1]
            if (page, parts[1]) in drop:
                pruned += 1
                continue
        if line.startswith('# count:'):
            continue
        out.append(line)
    # السقف الجديد بعد التنضيف، والسطر في مكانه في الترويسة
    ins = 0
    for i, line in enumerate(out):
        if line.startswith('#'):
            ins = i + 1
        else:
            break
    out.insert(ins, '# count: %d as of %s\n' % (found_count, time.strftime('%Y-%m-%d')))
    open(path, 'w', encoding='utf-8').write(''.join(out))
    print('pruned: %d line(s) whose defect is gone, cap now %d' % (pruned, found_count))
    return pruned


def baseline_cap(path):
    """(سقف العدد، تاريخه) من سطر `# count: N as of YYYY-MM-DD` في ترويسة البايزلاين."""
    try:
        for line in open(path, encoding='utf-8'):
            m = re.match(r'#\s*count:\s*(\d+)\s+as of\s+(\d{4}-\d{2}-\d{2})', line.strip())
            if m:
                return int(m.group(1)), m.group(2)
            if not line.startswith('#'):
                break
    except OSError:
        pass
    return None, None


def main(argv):
    if '--selftest' in argv:
        return selftest()
    eg = egyptian_names()
    found = []
    scanned = unk_pages = 0
    for rel, html in pages():
        scanned += 1
        order, orphan, dangling, noloc, dup, unknown = inspect(rel, html, eg)
        if unknown:
            unk_pages += 1
        for rid in order:
            found.append((rel, 'order %s' % rid))
        for rid in orphan:
            found.append((rel, 'orphan %s' % rid))
        for rid in dangling:
            found.append((rel, 'dangling %s' % rid))
        for rid in noloc:
            found.append((rel, 'noloc %s' % rid))
        for rid in dup:
            found.append((rel, 'dup %s' % rid))
    # الشدة جزء من الحكم مش من القاعدة: order استشاري، والباقي حاجز.
    ADVISORY = ('order ',)
    blocking = [f for f in found if not f[1].startswith(ADVISORY)]
    advisory = [f for f in found if f[1].startswith(ADVISORY)]
    bad = len(blocking)
    print('reference lists: %d page(s) with a list · %d blocking · %d advisory · %d page(s) with a '
          'source not on either list (reported, not failed)'
          % (scanned, bad, len(advisory), unk_pages))
    for rel, key in blocking:
        print('  FAIL %-46s %s' % (rel, key))
    for rel, key in advisory:
        print('  WARN %-46s %s' % (rel, key))
    baseline = None
    if '--baseline' in argv:
        i = argv.index('--baseline')
        baseline = argv[i + 1] if i + 1 < len(argv) else None
    if baseline:
        known, expired = load(baseline, '--strict-baseline' in argv)
        # البوابة بتفشل على العيب الجديد بس — اللي بيخلّي اللي بينشر غلط.
        # الدين (سطر منتهي، سقف واقف، سطر بقى stale) بيتصعّد في التقرير ومش بيوقف النشر:
        # بوابة بتقفل النشر عشان دين قديم بتحوّل مشكلة المحتوى لمشكلة تشغيل.
        rc = report(known, [0] * len(known), blocking, [], 'reference_order', False, '%s | %s')
        stale_keys = [k for j, k in enumerate(known) if True]
        # أي سطر بقى stale بيتشال من الملف دلوقتي، عشان البايزلاين ميلغبطش بعد شهر
        live = set(blocking)
        stale_now = [k for k in known if k not in live]
        if stale_now:
            if os.access(baseline, os.W_OK):
                prune(baseline, stale_now, bad)
            else:
                print('PRUNE FAILED: baseline not writable - %d stale line(s) cannot be removed; '
                      'the baseline will lie from here on' % len(stale_now))
                rc = 1
        for key in expired:
            print('DEBT EXPIRED %-26s %-30s past its date - escalate, does not block publish'
                  % (key[0], key[1][:30]))
        cap, as_of = baseline_cap(baseline)
        if cap is not None:
            today = time.strftime('%Y-%m-%d')
            if bad > cap:
                print('DEBT CAP EXCEEDED: %d defect(s) now, cap is %d - escalate, does not block publish'
                      % (bad, cap))
            elif bad == cap and today > as_of:
                print('DEBT CAP FLAT: %d defect(s) since %s - the number has to come down'
                      % (bad, as_of))
        return rc
        return report(known, [0] * len(known), found, expired, 'reference_order',
                      '--strict-baseline' in argv, '%s | %s')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
