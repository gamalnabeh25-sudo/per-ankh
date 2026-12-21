#!/usr/bin/env python3
"""A reference that names a subject must name one the page it sits on can show.

The tomb pages carry sources whose locator says where in a volume the subject is read:
«مقبرة حويا في الصفحات المطبوعة ٤٠٨–٤١٠», «مقبرة ميري رع في ص ٤٠٢–٤٠٥». On 2026-12-21 both
were wrong in the same way: the pages named in the locator are about someone else in that
volume, and the link beside them pointed at a different volume altogether. The number matched
the scan, so a gate that only compared numbers passed them.

What this gate can see from the tree, and what it says:

  unverified-subject  the subject the locator names must appear in the page's own body text,
                      not only in its <h1>/<h2> headings and not only in the site index.
  order-conflict      two pages that cite the same volume for two subjects whose order the site
                      itself declares (the tomb numbers) must not invert that order: when the
                      later tomb reads the earlier pages, one of the two locators is reading
                      someone else's pages. A signal for a reader, not a verdict: a volume may
                      group by theme rather than by number.
  offset-conflict     a locator that states both the printed page and the scan's image number
                      fixes the offset between them; two locators in one volume that fix
                      different offsets cannot both be right.
  mixed-digits        one volume's page numbers written in two numeral systems in the same run
                      of sources is a hand that stopped checking.

It cannot read the book, and it does not claim to. On 2026-12-21 it read 18 locators on the 12
tomb pages: unverified-subject found none, because the wrong entries named a subject their page
does carry. The finding that did fire was order-conflict, on the two Amarna pages.

A finding leaves the run only through a line in build/known_reference_subject_defects.txt that
names the check, the page, the source number, an owner, a date and why it is still open. A line
that has expired fails, and a line whose finding is gone fails as stale, so the list cannot fill
with ghosts. Every run prints the count whether it passes or fails: found, known, new, expired,
stale.

  python3 build/check_reference_subject.py --baseline build/known_reference_subject_defects.txt
  python3 build/check_reference_subject.py --json
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARABIC = '٠١٢٣٤٥٦٧٨٩'
TAGS = re.compile('<[^>]+>')
HEAD = re.compile(r'<(h1|h2|h3|nav|header)[^>]*>.*?</\1>', re.S)
VOL = re.compile(r'الجزء\s+([^\s،:]+)')
VOL2 = re.compile(r'ج\s*([٠-٩\d]+)')
PDF = re.compile(r'PDF\s*([٠-٩\d]+)\s*[–\-]\s*([٠-٩\d]+)')
PRINTED = re.compile(r'(?:المطبوعة|ص)\s*\.?\s*([٠-٩\d]+)(?:\s*[–\-]\s*([٠-٩\d]+))?')


def to_int(s):
    return int(''.join(str(ARABIC.index(c)) if c in ARABIC else c for c in s))


def is_arabic_digits(s):
    return any(c in ARABIC for c in s)


def plain(markup):
    return re.sub(r'\s+', ' ', TAGS.sub(' ', markup or '')).strip()


def body_text(html):
    """The page without its headings, nav and header: what a reader reads, not what labels it."""
    return plain(HEAD.sub(' ', html))


def subject_of(where):
    """The subject a locator claims for its pages: the clause before «في الصفحات» or «في ص».

    The nearest clause, not the whole run-up: a locator often opens with the volume's own span
    («ص ٣٩٩–٤٣٠، ومقبرة ميري رع في ص ٤٠٢–٤٠٥»), and taking all of it puts the volume's range
    into the subject. That is how this gate first reported «ومقبرة» as missing from a page that
    says «مقبرة ميري رع» in its own text.
    """
    m = re.search(r'^(.{3,80}?)\s+في\s+(?:الصفحات|ص)\b', where)
    if not m:
        return None
    return re.split(r'[،,]', m.group(1))[-1].strip(' ،.:')


def present(word, body):
    """Is this word on the page, allowing the conjunction Arabic glues to the front of it?"""
    cands = {word}
    if len(word) > 4 and word[0] in 'وفبل':
        cands.add(word[1:])
    if len(word) > 5 and word.startswith('وال'):
        cands.add(word[3:])
    if len(word) > 5 and word.startswith('بال'):
        cands.add(word[3:])
    return any(c in body for c in cands)


def words(s):
    return [w for w in re.sub(r'[^\w\s]', ' ', s).split() if len(w) >= 4]


def load_baseline(path):
    """(check, page, source) -> (lineno, owner, by, why). A line here is the only way out."""
    out = {}
    if not path or not os.path.exists(path):
        return out
    for lineno, line in enumerate(open(path, encoding='utf-8'), 1):
        body = line.split('#', 1)[0].strip()
        if not body:
            continue
        parts = [x.strip() for x in body.split('|')]
        if len(parts) < 3:
            continue
        meta = {}
        for p in parts[3:]:
            if ':' in p:
                k, v = p.split(':', 1)
                meta[k.strip()] = v.strip()
        out[(parts[0], parts[1], parts[2])] = (lineno, meta.get('owner'), meta.get('by'), meta.get('why'))
    return out


def collect():
    pages = sorted(glob.glob(os.path.join(ROOT, 'sites', '*', 'tombs', '*', 'record.json')))
    findings = []
    checked = 0
    unread = 0
    offsets, digits, by_vol = {}, {}, {}
    for rec_path in pages:
        d = json.load(open(rec_path, encoding='utf-8'))
        html_path = os.path.join(os.path.dirname(rec_path), 'index.html')
        html = open(html_path, encoding='utf-8', errors='replace').read() if os.path.exists(html_path) else ''
        body = body_text(html)
        rel = os.path.relpath(html_path, ROOT).replace(os.sep, '/')
        num = d.get('tomb_number')
        num = to_int(num) if num and all(c in ARABIC or c.isdigit() for c in num) else None
        vol = None
        for s in d.get('sources') or []:
            where = s.get('where') or ''
            title = s.get('title') or ''
            mv = VOL.search(title) or VOL2.search(title)
            if mv:
                vol = mv.group(1)
            loc = PRINTED.search(where)
            if not loc:
                # A source with no page locator is not a pass: this gate has nothing to say
                # about it, and the count says so out loud.
                unread += 1
                continue
            checked += 1
            subj = subject_of(where)
            if subj:
                missing = [w for w in words(subj) if not present(w, body)]
                if missing:
                    findings.append(('unverified-subject', rel, s.get('n'),
                                     'locator names «%s», the page body never says: %s'
                                     % (subj, ', '.join(missing))))
            mp = PDF.search(where)
            if mp:
                off = to_int(mp.group(1)) - to_int(loc.group(1))
                key = vol or title[:30]
                offsets.setdefault(key, {}).setdefault(off, []).append(rel)
                if len(offsets[key]) > 1:
                    findings.append(('offset-conflict', rel, s.get('n'),
                                     'volume %s now fixes offsets %s between the printed page and the PDF image'
                                     % (key, sorted(offsets[key]))))
            key = vol or title[:30]
            digits.setdefault(key, set()).add('ar' if is_arabic_digits(loc.group(1)) else 'ascii')
            if len(digits[key]) > 1:
                findings.append(('mixed-digits', rel, s.get('n'),
                                 'volume %s writes its page numbers in both Arabic-Indic and ASCII digits' % key))
            if num is not None:
                by_vol.setdefault(key, set()).add((num, to_int(loc.group(1)), rel, subj or ''))
    for key, rows in by_vol.items():
        rows = sorted(rows)
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i], rows[j]
                if a[0] < b[0] and a[1] > b[1] and a[2] != b[2]:
                    findings.append(('order-conflict', a[2], '1',
                                     'tomb %d cites %s p.%d, tomb %d cites %s p.%d: the later tomb reads the '
                                     'earlier pages' % (a[0], key, a[1], b[0], key, b[1])))
    seen, uniq = set(), []
    for f in findings:
        if f not in seen:
            seen.add(f)
            uniq.append(f)
    return len(pages), checked, unread, uniq


def main(argv):
    as_json = '--json' in argv
    baseline_path = None
    if '--baseline' in argv:
        baseline_path = argv[argv.index('--baseline') + 1]
    baseline = load_baseline(baseline_path)
    today = datetime.date.today()
    npages, checked, unread, findings = collect()
    keys = [(f[0], f[1], str(f[2])) for f in findings]
    known, new, expired = [], [], []
    for f, k in zip(findings, keys):
        if k not in baseline:
            new.append(f)
            continue
        lineno, owner, by, why = baseline[k]
        try:
            due = datetime.date.fromisoformat(by) if by else None
        except ValueError:
            due = None
        if due and due < today:
            expired.append((f, lineno, by))
        elif not owner or not by or not why:
            expired.append((f, lineno, by))
        else:
            known.append(f)
    stale = sorted(set(baseline) - set(keys))
    summary = ('reference subject: %d page(s) · %d locator(s) read · %d source(s) with no page locator, '
               'not readable here · %d found | %d known | %d new | %d expired | %d stale'
               % (npages, checked, unread, len(findings), len(known), len(new), len(expired), len(stale)))
    if as_json:
        print(json.dumps({'pages': npages, 'locators': checked, 'unread': unread,
                          'found': len(findings), 'known': len(known),
                          'new': len(new), 'expired': len(expired), 'stale': len(stale),
                          'findings': [{'check': f[0], 'page': f[1], 'source': f[2], 'detail': f[3]} for f in findings]},
                         ensure_ascii=False, indent=1))
        return 1 if (new or expired or stale) else 0
    print(summary)
    for f in new:
        print('  NEW      %-18s %s [%s] %s' % (f[0], f[1], f[2], f[3]))
    for f, lineno, by in expired:
        print('  EXPIRED  %-18s %s [%s] line %d ran out on %s' % (f[0], f[1], f[2], lineno, by))
    for k in stale:
        print('  STALE    %-18s %s [%s] no longer found, remove the line' % (k[0], k[1], k[2]))
    for f in known:
        print('  known    %-18s %s [%s] %s' % (f[0], f[1], f[2], f[3]))
    return 1 if (new or expired or stale) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
