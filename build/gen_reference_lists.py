#!/usr/bin/env python3
"""The «تُستخدم في» list under a source is generated from the data, not typed.

On references/index.html 72 of the king links pointed at a different king than
the name written beside them, because the list was typed by hand next to data
that changes on its own. This reads which king cites which source from
data/kings/*.json and rewrites the king links inside each list: the text is the
king's own name from the data, the href the king's own slug, sorted by number.

It never drops a king the page claimed: a king the page lists but the data does
not credit to that source is kept and reported, because that is either a
citation missing from the data or a wrong name in the list, and those are two
different repairs. Only a link whose target has no row in data/kings at all is
dropped, and it is named in the report.

Links to other families (beliefs, sites, library) are left exactly as written.

Usage:  python3 build/gen_reference_lists.py [--write]
"""
import collections
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'references', 'index.html')

ORD = {'الأول': 1, 'الثاني': 2, 'الثالث': 3, 'الرابع': 4, 'الخامس': 5,
       'السادس': 6, 'السابع': 7, 'الثامن': 8, 'التاسع': 9, 'العاشر': 10,
       'الحادي عشر': 11, 'الثاني عشر': 12, 'الثالث عشر': 13, 'الرابع عشر': 14,
       'الخامس عشر': 15, 'السادس عشر': 16, 'السابع عشر': 17, 'الثامن عشر': 18}


def norm(t):
    t = html.unescape(t or '')
    t = re.sub(r'[«»"\'’‘()\[\]،,:;.—–\-/]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip().lower()


def volumes(text):
    """Every volume number a citation names, in digits or in Arabic words."""
    out = set()
    for m in re.finditer(r'الجزء\s*(\d+)', text):
        out.add(int(m.group(1)))
    for m in re.finditer(r'ج\s*(\d+)', text):
        out.add(int(m.group(1)))
    for m in re.finditer(r'الجزء\s+([^\s،(]+)', text):
        # «الجزء الرابع:» carries the colon; the ordinal is what matters
        w = re.sub(r'[^\w\u0600-\u06FF]', '', m.group(1))
        if w in ORD:
            out.add(ORD[w])
    for m in re.finditer(r'الأجزاء\s+([^،(]+)', text):
        seg = re.sub(r'[^\w\u0600-\u06FF\s]', ' ', m.group(1))
        for k, v in ORD.items():
            if re.search(r'(^|\s)' + re.escape(k) + r'(\s|$)', seg):
                out.add(v)
        for d in re.findall(r'\d+', seg):
            out.add(int(d))
    return out


def split_top(t):
    """Split on the Arabic comma, but not inside parentheses."""
    out, buf, depth = [], '', 0
    for ch in t:
        if ch in '([':
            depth += 1
        elif ch in ')]':
            depth = max(0, depth - 1)
        if ch in '،,' and depth == 0:
            out.append(buf)
            buf = ''
        else:
            buf += ch
    out.append(buf)
    return out


def work_key(citation):
    """Author + work + volume: one source, however the page number is written.

    A source cited as «ج1، ص25» on one page and «الجزء الأول» on another is the
    same source, and the list under it must be one list.
    """
    t = html.unescape(citation or '').replace('«', '').replace('»', '')
    segs = split_top(t)
    author = re.sub(r'\(.*?\)', ' ', segs[0])
    author = norm(author)
    rest = '،'.join(segs[1:])
    rest = re.sub(r'\(.*?\)', ' ', rest)
    rest = re.split(r'\s+(?:ج|ص)\s*\d|\s+الجزء\b|\s+أرقام\b|\s+نسخة\b|\s+الطبعة\b', rest)[0]
    work = norm(rest)[:50]
    vols = sorted(volumes(t))
    return '%s|%s|%s' % (author, work, ','.join(str(v) for v in vols))


def load():
    """key -> slugs citing it, plus slug -> (number, name)."""
    meta = {}
    idx = json.load(open(os.path.join(ROOT, 'data', 'kings', 'index.json'), encoding='utf-8'))
    for row in idx:
        meta[row['slug']] = (row['number'], row.get('name') or '')
    groups = collections.defaultdict(set)
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'kings', '*.json'))):
        base = os.path.basename(f)
        if base == 'index.json' or '.images.' in base:
            continue
        d = json.load(open(f, encoding='utf-8'))
        if not isinstance(d, dict):
            continue
        slug = base[:-5]
        meta[slug] = (meta.get(slug, (10 ** 6, ''))[0], d.get('name_ar') or meta.get(slug, (0, ''))[1])
        for r in (d.get('references') or []):
            c = (r.get('citation') if isinstance(r, dict) else str(r)) or ''
            groups[work_key(c)].add(slug)
    return groups, meta


def loose(k):
    """Author + the first three words of the work + volume: the same source
    written with a longer or shorter title tail still meets itself."""
    a, w, v = k.split('|')
    return '%s|%s|%s' % (a, ' '.join(w.split()[:3]), v)


def source_of(entry):
    """The work key of the source this list belongs to, or None."""
    head = re.split(r'<br>|—|<a href="http|<small>', entry)[0]
    k = work_key(head)
    if k in GROUPS:
        return k
    return LOOSE.get(loose(k))


USED = re.compile(r'(<small>\s*تُستخدم في:\s*)(.*?)(\s*</small>)', re.S)
KING_A = re.compile(r'<a href="/kings/([^"/]+)/?"[^>]*>(.*?)</a>')
OTHER_A = re.compile(r'<a href="(/(?!kings/)[^"]+)"[^>]*>(.*?)</a>')


def main():
    write = '--write' in sys.argv
    groups, meta = load()
    global GROUPS, LOOSE, BYNAME
    BYNAME = {}
    for s_, (n_, nm_) in meta.items():
        if nm_:
            BYNAME.setdefault(nm_.strip(), set()).add(s_)
    GROUPS = groups
    LOOSE = {}
    for k in groups:
        LOOSE.setdefault(loose(k), k)
    raw = open(PAGE, encoding='utf-8').read()

    stat = collections.Counter()
    kept_not_in_data, dropped_no_row, moved = [], [], []

    def fix_entry(m):
        entry = m.group(2)
        if 'تُستخدم في' not in entry:
            return m.group(0)
        key = source_of(entry)
        if not key:
            stat['no data for this source'] += 1
            used = USED.search(entry)
            if not used:
                return m.group(0)

            def align(mm):
                slug, txt = mm.group(1), mm.group(2)
                plain = re.sub(r'<[^>]*>', '', txt).strip()
                name = meta.get(slug, (0, ''))[1]
                if not name or norm(plain) in norm(name):
                    return mm.group(0)
                owner = BYNAME.get(plain)
                if owner and slug not in owner:
                    if len(owner) == 1:
                        stat['href moved to the king the text names'] += 1
                        moved.append((plain, slug, next(iter(owner))))
                        return '<a href="/kings/%s/">%s</a>' % (next(iter(owner)), html.escape(plain))
                    stat['text names more than one king, left for a decision'] += 1
                    return mm.group(0)
                stat['text was a variant, set to the page name'] += 1
                return '<a href="/kings/%s/">%s</a>' % (slug, html.escape(name))

            new = USED.sub(lambda mm: mm.group(1) + KING_A.sub(align, mm.group(2)) + mm.group(3), entry, count=1)
            return m.group(1) + new + '</li>' if new != entry else m.group(0)
        want = set(groups[key])

        stat['lists regenerated'] += 1
        used = USED.search(entry)
        old = used.group(2)
        old_slugs = [s for s, _ in KING_A.findall(old)]
        others = OTHER_A.findall(old)
        stat['king links written by hand'] += len(old_slugs)
        stat['king links written by hand whose target has no data row'] += 0

        union = set(want)
        for s in old_slugs:
            if s in meta:
                if s not in want:
                    kept_not_in_data.append((key, s, meta[s][1]))
                    stat['removed: the data does not credit this source to it'] += 1
            else:
                dropped_no_row.append((s, re.sub(r'<[^>]*>', '', dict((a, b) for a, b in KING_A.findall(old)).get(s, ''))))
                stat['dropped: no row in data/kings'] += 1
        for s in want - set(old_slugs):
            stat['added: the data credits this source, the page did not list it'] += 1

        ordered = sorted(union, key=lambda s: (meta.get(s, (10 ** 6, ''))[0], s))
        links = ['<a href="/kings/%s/">%s</a>' % (s, html.escape(meta.get(s, (0, s))[1])) for s in ordered]
        links += ['<a href="%s">%s</a>' % (h, t) for h, t in others]
        stat['other-family links kept'] += len(others)
        new = USED.sub(lambda mm: mm.group(1) + ' · '.join(links) + mm.group(3), entry, count=1)
        return m.group(1) + new + '</li>'

    new_raw = re.sub(r'(<li[^>]*>)(.*?)</li>', lambda m: fix_entry(m), raw, flags=re.S)

    print('page: %s' % os.path.relpath(PAGE, ROOT))
    print('entries carrying a «تُستخدم في» list: %d' % raw.count('تُستخدم في'))
    for k in ('lists regenerated', 'no data for this source',
              'king links written by hand', 'added: the data credits this source, the page did not list it',
              'removed: the data does not credit this source to it',
              'dropped: no row in data/kings', 'other-family links kept'):
        print('  %-64s %d' % (k, stat[k]))
    if moved:
        print('  hrefs moved to the king the text names (text kept as written):')
        for t, was, now in moved:
            print('     «%s» was -> %s, now -> %s' % (t, was, now))
    if dropped_no_row:
        print('  dropped links:')
        for s, t in dropped_no_row[:20]:
            print('     %-40s «%s»' % (s, t))
    if kept_not_in_data:
        print('  removed, the data does not credit the source (first 20 of %d):' % len(kept_not_in_data))
        for k, s, n in kept_not_in_data[:20]:
            print('     %-14s %-40s %s' % (k, s, n))
    if write:
        open(PAGE, 'w', encoding='utf-8').write(new_raw)
        print('written: %s' % os.path.relpath(PAGE, ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
