#!/usr/bin/env python3
"""The spoken layer carries no Latin letter. Not few. None.

The audio script is built by build/gen_spoken.py from the same data the page is
built from, with the page's apparatus removed: catalogue numbers, English book
titles, quoted English, citation brackets, the editor's notes about what he could
not check, internal headings. This gate is what makes that promise checkable. It
fails on:

  * any Latin letter inside a spoken string
  * a kings page with no spoken file
  * a section that has a narration but no spoken entry

--source checks the narration fields themselves instead of the spoken files. Run
it against a tree that has not been converted yet: it must fail, or the gate is
looking at nothing.

  python3 build/check_spoken.py [--source] [paths...]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPOKEN = os.path.join(ROOT, 'data/narration/spoken')
LATIN = re.compile(r'[A-Za-zÀ-ÖØ-öø-ÿ]')
# The four shapes the reader named on 2026-12-13, each of which a listener hears as a
# stumble: a comma before a full stop, a space before punctuation, a dash between two
# numbers, «1849ق.م» with no space, and a sentence that stops on a function word.
SHAPES = [
    ('comma before full stop', re.compile(r'،\s*[.؟!]')),
    ('space before punctuation', re.compile(r'\s+[.،؛:!؟]')),
    ('dash between numbers', re.compile(r'\d\s*[–—-]\s*\d')),
    ('date glued to ق.م', re.compile(r'\dق')),
    ('ends on a function word', re.compile(r'(?:^|\s)(?:و|من|في|على|عن|إلى|لا|وموقع)\.?\s*$')),
    ('lone waw', re.compile(r'(?:^|[\s،.])(و)(?=[\s،.]|$)')),
    ('colon before punctuation', re.compile(r':\s*[،.]')),
    ('waw then a verb', re.compile(r'(?:^|[\.؟!]\s*)و\s+(?:تقول|يقول|تذكر|يذكر|ترى|يرى|تضع|يضع)')),
    # The page's own furniture, said aloud. The audio narrates the content, not the
    # interface: box titles, labels and hints belong on the screen. This is the third
    # time the same family of leak appeared in a different shape (a badge, a widget
    # instruction, then a disclaimer paragraph that read three box titles in a row),
    # so it is a class check now, not a one-off repair.
    ('furniture: قراءة الصفحة', re.compile(r'قراءة الصفحة')),
    ('furniture: ميزان الأدلة', re.compile(r'ميزان الأدلة')),
    ('furniture: ما كُتب تحت', re.compile(r'ما ك[ُ]?تب تحت')),
    ('furniture: ما تقوله المصادر عن حدوده', re.compile(r'ما تقوله المصادر عن حدوده')),
    ('furniture: المعاينة', re.compile(r'المعاينة')),
    ('furniture: تنبيه', re.compile(r'تنبيه')),
    ('furniture: اضغط/اختر', re.compile(r'اضغط|اختر')),
    ('furniture: هذا القسم', re.compile(r'هذا القسم')),
    ('furniture: وكل شرح مأخوذ', re.compile(r'وكل شرح مأخوذ')),
    ('unverified badge', re.compile(r'لم\s*ي[ُ]?تحقق\s*منه')),
]


def kings_files():
    return sorted(p for p in glob.glob(os.path.join(ROOT, 'data/kings/*.json'))
                  if not p.endswith(('index.json', 'old-kingdom.json')) and '.images.' not in p)


def check_spoken():
    bad, seen_files, seen_sections = [], 0, 0
    for p in kings_files():
        slug = os.path.basename(p)[:-5]
        d = json.load(open(p, encoding='utf-8'))
        ids = [s.get('id') for s in d.get('sections') or []
               if (s.get('narration') or '').strip()
               and (s.get('id') or '').lower() not in ('refs', 'sources', 'bibliography', 'references')]
        sp_path = os.path.join(SPOKEN, slug + '.json')
        if not os.path.exists(sp_path):
            if ids:
                bad.append((slug, '-', 'no spoken file'))
            continue
        seen_files += 1
        sp = json.load(open(sp_path, encoding='utf-8'))
        got = {s.get('id'): s.get('spoken') or '' for s in sp.get('sections') or []}
        for sid in ids:
            if sid not in got:
                bad.append((slug, sid, 'section has no spoken entry'))
        for sid, text in got.items():
            seen_sections += 1
            letters = LATIN.findall(text)
            if letters:
                bad.append((slug, sid, 'Latin letter: %s' % ''.join(sorted(set(letters)))))
            for name, rx in SHAPES:
                if rx.search(text.strip()):
                    bad.append((slug, sid, name))
    return seen_files, seen_sections, bad


def check_source(paths):
    bad, seen = [], 0
    for p in paths or kings_files():
        d = json.load(open(p, encoding='utf-8'))
        slug = os.path.basename(p)[:-5]
        for s in d.get('sections') or []:
            nar = s.get('narration') or ''
            if not nar:
                continue
            seen += 1
            if LATIN.search(nar):
                bad.append((slug, s.get('id'), 'narration carries Latin'))
    return seen, bad


def read_baseline(path):
    """Known defects, one `slug<TAB>section<TAB>reason` per line.

    A defect that is already in the file is counted and named, never hidden, and
    the gate still fails on any defect that is not. Same shape as the baselines
    the markup, head and bracket guards use.
    """
    known = set()
    if not path or not os.path.exists(path):
        return known
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) == 3:
            known.add(tuple(parts))
    return known


def main(argv):
    if '--source' in argv:
        seen, bad = check_source([a for a in argv if not a.startswith('--')])
        for slug, sid, why in bad[:20]:
            print('FAIL %-24s %-8s %s' % (slug, sid, why))
        print('\n%d narration sections checked, %d carry a Latin letter' % (seen, len(bad)))
        return 1 if bad else 0
    bl = None
    if '--baseline' in argv:
        bl = argv[argv.index('--baseline') + 1]
    elif os.path.exists('build/known_spoken_defects.txt'):
        bl = 'build/known_spoken_defects.txt'
    known = read_baseline(bl)
    files, sections, bad = check_spoken()
    new = [b for b in bad if b not in known]
    for slug, sid, why in new[:20]:
        print('FAIL %-24s %-8s %s' % (slug, sid, why))
    print('\n%d spoken files, %d spoken sections checked, %d defect(s), %d baselined, %d new'
          % (files, sections, len(bad), len(bad) - len(new), len(new)))
    return 1 if new else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
