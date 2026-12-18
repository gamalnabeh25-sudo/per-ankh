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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'build'))
from baseline_ladder import load, report  # noqa: E402

REF_OL = '<ol class="rl">'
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
        if REF_OL in s:
            yield os.path.relpath(p, ROOT), s


def inspect(rel, html, eg):
    """(order violations, orphans, dangling, unknown item names)"""
    k = html.find(REF_OL)
    items = [(m.group(1), re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', m.group(2))))
             for m in re.finditer(r'<li id="(r\d+)">(.*?)</li>', html[k:], re.S)]
    kinds = [classify(t, eg) for _, t in items]
    order = []
    seen_foreign = False
    for (rid, text), kind in zip(items, kinds):
        if kind == 'F':
            seen_foreign = True
        elif kind == 'EG' and seen_foreign:
            order.append(rid)
    body = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
    cites = set(re.findall(r'href="#(r\d+)"', body))
    ids = [rid for rid, _ in items]
    orphan = [rid for rid in ids if rid not in cites]
    dangling = sorted(c for c in cites if c not in ids)
    unknown = [text[:60] for (rid, text), kind in zip(items, kinds) if kind == 'K']
    return order, orphan, dangling, unknown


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
    order, orphan, dangling, unknown = inspect('bad', bad, eg)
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
    order, _, _, _ = inspect('domain', domain, ['نور الدين'])
    if order:
        print('SELF-TEST FAIL: a domain was read as a scholar: %r' % (order,))
        ok = False
    if classify('Gaston Maspero, Les mastabas', ['نور الدين']) != 'F':
        print('SELF-TEST FAIL: Maspero the scholar is no longer foreign')
        ok = False
    print('selftest: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    eg = egyptian_names()
    found = []
    scanned = unk_pages = 0
    for rel, html in pages():
        scanned += 1
        order, orphan, dangling, unknown = inspect(rel, html, eg)
        if unknown:
            unk_pages += 1
        for rid in order:
            found.append((rel, 'order %s' % rid))
        for rid in orphan:
            found.append((rel, 'orphan %s' % rid))
        for rid in dangling:
            found.append((rel, 'dangling %s' % rid))
    bad = len(found)
    print('reference lists: %d page(s) with a list · %d defect(s) · %d page(s) with a source '
          'not on either list (reported, not failed)' % (scanned, bad, unk_pages))
    for rel, key in found:
        print('  FAIL %-46s %s' % (rel, key))
    baseline = None
    if '--baseline' in argv:
        i = argv.index('--baseline')
        baseline = argv[i + 1] if i + 1 < len(argv) else None
    if baseline:
        known, expired = load(baseline, '--strict-baseline' in argv)
        return report(known, [0] * len(known), found, expired, 'reference_order',
                      '--strict-baseline' in argv, '%s | %s')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
