#!/usr/bin/env python3
"""A link whose text names a king must land on that king's page.

A 200 is not proof: /kings/142-amnmsw/ answered 200 and landed on Amunmose
while the link text said Psamtik II. So the text has to name a king we know,
and the link has to land on that same king.

The names come from two places, both ours: name_ar in data/kings (what the
generators write) and the name part of each page's own <title> (what the reader
sees). A spelling that appears in either is recognised as that king, so a
variant is not a wrong link; landing on a different king is.

Links whose text is not a king's name at all - «المعبودات», «المكتبة», «الأسرة
13» - are counted and skipped, and the report says how many, so the number
states what was compared and what was passed over.
"""
import glob
import json
import os
import re
import sys


def norm(t):
    """Letters and digits only: parentheses, hyphens and spaces are formatting,
    not a different king. A missing letter is a different king."""
    return ''.join(ch for ch in t if ch.isalnum())


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def title(path):
    if not os.path.isfile(path):
        return ''
    t = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'<title>([^<]*)', t)
    if m:
        return m.group(1).strip()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
    return re.sub(r'<[^>]*>', '', m.group(1)).strip() if m else ''


def title_name(t):
    return re.split(r'[|—]', t or '')[0].strip()


def load():
    """norm(name) -> set of slugs, from the data and from each page title."""
    data, titled, slugs = {}, {}, set()
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'kings', '*.json'))):
        base = os.path.basename(f)
        if base == 'index.json' or '.images.' in base:
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        slug = base[:-5]
        slugs.add(slug)
        if d.get('name_ar'):
            data.setdefault(norm(d['name_ar']), set()).add(slug)
    for slug in slugs:
        n = title_name(title(os.path.join(ROOT, 'kings', slug, 'index.html')))
        if n:
            titled.setdefault(norm(n), set()).add(slug)
    return data, titled, slugs


def main():
    data, titled, slugs = load()
    known = set(data) | set(titled)
    rows, bad = [], []
    total = skipped = 0
    for page in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        raw = open(page, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'<a[^>]+href="(/kings/[^"]+)"[^>]*>(.*?)</a>', raw, re.S):
            href, text = m.group(1), re.sub(r'<[^>]*>', '', m.group(2)).strip()
            total += 1
            key = norm(text)
            if not key or key not in known:
                skipped += 1
                continue
            slug = href.strip('/').split('/')[1]
            owners = data.get(key, set()) | titled.get(key, set())
            ok = slug in owners
            rows.append((os.path.relpath(page, ROOT), text, href, slug, ok))
            if not ok:
                bad.append(rows[-1])
    print('links to /kings/ found: %d | text names a king, compared: %d | text names no king, '
          'skipped: %d | wrong: %d | pages with a wrong link: %d'
          % (total, len(rows), skipped, len(bad), len({b[0] for b in bad})))
    for r in bad:
        print('  WRONG %s: «%s» -> %s | that link lands on «%s»'
              % (r[0], r[1], r[2], title_name(title(os.path.join(ROOT, 'kings', r[3], 'index.html')))))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
