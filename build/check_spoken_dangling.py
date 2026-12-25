#!/usr/bin/env python3
"""A spoken sentence must not end on a function word.

The spoken layer drops Latin spans and citation brackets. When the thing it drops
is what a preposition was pointing at, the sentence arrives broken: «وتصفه
الموسوعة البريطانية بـ.», «والمصدر نفسه يصفه بصيغة.», «نسبها كايزر ودراير، ثم.».
The page is whole; only the ear gets the broken sentence, which is why nobody saw
these until the audio side read the scripts.

This gate reads every spoken file that exists, splits it into sentences, and fails
when a sentence's last word is a preposition, a conjunction or a relative pronoun.
Legitimate Arabic that ends on one of them is listed in known_spoken_dangling.txt
with the reason.

  python3 build/check_spoken_dangling.py [--baseline build/known_spoken_dangling.txt]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'narration', 'spoken')

# The words that cannot end a sentence. A name that was transliterated is not here:
# the fix for a dangling word is to translate the name, not to drop it.
# «لا» and «أو» at the end of a sentence are good Arabic here: «وصالح لا.», «أم لا.»
# They are not on this list. A standalone «ب» is always a defect: it is a preposition
# whose object was dropped.
DANGLING = {
    'بـ', 'ب', 'بصيغة', 'ثم', 'عن', 'من', 'إلى', 'على', 'في', 'أن', 'إن', 'التي',
    'الذي', 'الذين', 'حسب', 'وفق', 'قد', 'كما', 'عند', 'بين', 'مع',
}
BARE_BA = re.compile(r'(?:^|\s)بـ?(?:\s|$)')
SPLIT = re.compile(r'(?<=[.؟!])\s+')
TRAIL = re.compile(r'[»«"\'()\[\]،؛:.\s]+$')


def last_word(sentence):
    s = TRAIL.sub('', sentence.strip())
    if not s:
        return ''
    return s.split()[-1]


def load_baseline(path):
    known = {}
    if not path or not os.path.exists(path):
        return known
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [p.strip() for p in line.split('|')]
        if len(parts) < 2 or '/' not in parts[0]:
            continue
        slug, section = parts[0].rsplit('/', 1)
        known[(slug, section)] = parts[1]
    return known


def main(argv):
    baseline_path = os.path.join(ROOT, 'build', 'known_spoken_dangling.txt')
    if '--baseline' in argv:
        baseline_path = argv[argv.index('--baseline') + 1]
    known = load_baseline(baseline_path)
    found = []
    files = sorted(glob.glob(os.path.join(OUT, '*.json')))
    for path in files:
        slug = os.path.basename(path)[:-5]
        try:
            data = json.load(open(path, encoding='utf-8'))
        except Exception as exc:
            print('FAIL %s: %s' % (slug, exc))
            return 1
        for sec in data.get('sections', []):
            text = sec.get('spoken') or ''
            for sentence in SPLIT.split(text):
                w = last_word(sentence)
                if w in DANGLING:
                    found.append((slug, sec.get('id') or '', w, sentence.strip()))
                elif BARE_BA.search(sentence.strip()):
                    found.append((slug, sec.get('id') or '', 'ب', sentence.strip()))
    hits = [(s, i, w, t) for (s, i, w, t) in found if (s, i) not in known or known[(s, i)] != w]
    stale = [k for k in known if not any((s, i) == k for (s, i, _, _) in found)]
    scripts = sorted({h[0] for h in hits})
    print('spoken dangling: %d section(s) in %d file(s) | %d on the list | %d new | %d stale'
          % (len(hits), len(scripts), len(known), len(hits), len(stale)))
    for h in hits[:20]:
        print('  NEW  %s/%s  [%s]  %s' % (h[0], h[1], h[2], h[3][:110]))
    for k in stale:
        print('  STALE %s/%s  (no longer ends on a function word)' % k)
    return 1 if (hits or stale) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
