#!/usr/bin/env python3
"""A link whose text is a king's name must land on that king's page.

The old link check asked whether the target returns 200. A 200 is not proof the
link is right: /kings/142-amnmsw/ returns 200 and lands on Amunmose, while the
link text said Psamtik II. This reads the target's own <title> and compares.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def kings():
    names = {}
    for f in glob.glob(os.path.join(ROOT, 'data', 'kings', '*.json')):
        if 'images' in f:
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if isinstance(d, dict) and d.get('name_ar'):
            names[os.path.basename(f)[:-5]] = d['name_ar'].strip()
    return names

def title(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'<title>([^<]*)', t)
    if not m:
        m = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        if not m:
            return ''
        return re.sub(r'<[^>]*>', '', m.group(1)).strip()
    return m.group(1).strip()

def main():
    names = kings()
    by_slug = {s: n for s, n in names.items()}
    rows, bad = [], []
    total_links = skipped = 0
    for page in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        raw = open(page, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'<a[^>]+href="(/kings/[^"]+)"[^>]*>(.*?)</a>', raw, re.S):
            href, text = m.group(1), re.sub(r'<[^>]*>', '', m.group(2)).strip()
            total_links += 1
            if not text or text not in {n for n in by_slug.values()}:
                skipped += 1
                continue
            slug = href.strip('/').split('/')[1]
            target = os.path.join(ROOT, 'kings', slug, 'index.html')
            tt = title(target) if os.path.isfile(target) else '(no page)'
            ok = text in tt
            rows.append((os.path.relpath(page, ROOT), text, href, tt, ok))
            if not ok:
                bad.append(rows[-1])
    print('links to /kings/ found: %d | text is a king name, compared: %d | not a king name, '
          'skipped: %d | wrong: %d | pages with a wrong link: %d'
          % (total_links, len(rows), skipped, len(bad), len({b[0] for b in bad})))
    for r in bad[:40]:
        print('  WRONG %s: «%s» -> %s | target title: %s' % (r[0], r[1], r[2], r[3][:60]))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
