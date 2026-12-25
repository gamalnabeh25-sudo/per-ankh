#!/usr/bin/env python3
"""A sentence must not end on a function word, in any layer a listener or reader meets.

The spoken layer drops Latin spans and page numbers by rule. When the thing it drops
is what a preposition was pointing at, the sentence arrives broken: «وتصفه الموسوعة
البريطانية بـ.», «والمصدر نفسه يصفه بصيغة.», «نسبها كايزر ودراير، ثم.», and
«الفصل يبدأ ب وينتهي … عند،». The page was whole in those cases, so only the ear got
it; the same shape can also land on the page and in the narration string, which is why
this gate reads all three layers rather than the spoken files alone.

A sentence fails when its last word is a preposition, a conjunction or a relative
pronoun, when a bare «ب» or «بـ» stands alone between spaces, or when one of them sits
directly before a comma or a semicolon. Legitimate Arabic that ends on one of them is
listed in known_spoken_dangling.txt with the reason.

  python3 build/check_spoken_dangling.py [--baseline build/known_spoken_dangling.txt]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# «لا» and «أو» at the end of a sentence are good Arabic here: «وصالح لا.», «أم لا.»
# They are not on this list. A standalone «ب» is always a defect: it is a preposition
# whose object was dropped.
DANGLING = {
    'بـ', 'ب', 'بصيغة', 'ثم', 'عن', 'من', 'إلى', 'على', 'في', 'أن', 'إن', 'التي',
    'الذي', 'الذين', 'حسب', 'وفق', 'قد', 'كما', 'عند', 'بين', 'مع',
}
SPLIT = re.compile(r'(?<=[.؟!])\s+')
TRAIL = re.compile(r'[»«"\'()\[\]،؛:.\s]+$')
BARE_BA = re.compile(r'(?:^|\s)بـ?(?:\s|$)')
# A preposition left in front of a comma is the same defect mid-sentence: «… عند، ثم …».
# Only the words that cannot end a clause are here; «إن» and «التي» are left out
# because a king's name («نتر إن، ويكتب …») and a relative clause both use them.
BEFORE_COMMA = re.compile(r'(?:^|\s)(بـ|ب|بصيغة|ثم|عن|عند|إلى|من|في|على|حسب|وفق)\s*[،؛]\s*(?=ثم|و|أو|لكن|$|[.])')


def last_word(sentence):
    s = TRAIL.sub('', sentence.strip())
    if not s:
        return ''
    return s.split()[-1]


def sentences(text):
    return [s for s in SPLIT.split(text or '') if s.strip()]


def page_texts():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        if '/.git/' in path or path.startswith(os.path.join(ROOT, 'build')):
            continue
        try:
            raw = open(path, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        raw = re.sub(r'<script.*?</script>', ' ', raw, flags=re.S)
        raw = re.sub(r'<style.*?</style>', ' ', raw, flags=re.S)
        rel = os.path.relpath(path, ROOT)
        for i, para in enumerate(re.findall(r'<p[^>]*>(.*?)</p>', raw, re.S)):
            text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', para)).strip()
            if text:
                out.append(('page', rel, 'p%d' % i, text))
    return out


def json_texts():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'data', '**', '*.json'), recursive=True)):
        try:
            data = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        rel = os.path.relpath(path, ROOT)
        layer = 'spoken' if '/narration/spoken/' in rel.replace('\\', '/') else 'narration'
        for sec in data.get('sections') or []:
            if not isinstance(sec, dict):
                continue
            key = sec.get('id') or sec.get('heading') or ''
            text = sec.get('spoken') if layer == 'spoken' else sec.get('narration')
            if text:
                out.append((layer, rel, key, text))
    return out


def load_baseline(path):
    known = {}
    if not path or not os.path.exists(path):
        return known
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [p.strip() for p in line.split('|')]
        if len(parts) < 4:
            continue
        why = parts[4] if len(parts) > 4 else ''
        known[(parts[0], parts[1], parts[2])] = (parts[3], why)
    return known


def main(argv):
    baseline_path = os.path.join(ROOT, 'build', 'known_spoken_dangling.txt')
    if '--baseline' in argv:
        baseline_path = argv[argv.index('--baseline') + 1]
    known = load_baseline(baseline_path)
    found = []
    per_layer = {}
    for layer, rel, key, text in page_texts() + json_texts():
        per_layer[layer] = per_layer.get(layer, 0) + 1
        for sentence in sentences(text):
            w = last_word(sentence)
            bad = None
            if w in DANGLING:
                bad = w
            elif BARE_BA.search(sentence.strip()):
                bad = 'ب'
            elif BEFORE_COMMA.search(sentence):
                bad = BEFORE_COMMA.search(sentence).group(1)
            if bad:
                found.append((layer, rel, key, bad, sentence.strip()))
    hits = [h for h in found if (h[0], h[1], h[2]) not in known or known[(h[0], h[1], h[2])][0] != h[3]]
    stale = [k for k in known if not any((h[0], h[1], h[2]) == k for h in found)]
    files = sorted({(h[0], h[1]) for h in hits})
    held = [k for k in known if known[k][1].lower().startswith('held')]
    print('dangling: %d section(s) in %d file(s) | layers read: %s | %d on the list (%d held for a decision) | %d new | %d stale'
          % (len(hits), len(files),
             ' '.join('%s=%d' % (k, v) for k, v in sorted(per_layer.items())),
             len(known), len(held), len(hits), len(stale)))
    for h in hits[:25]:
        print('  NEW  %-9s %s %s [%s]  %s' % (h[0], h[1], h[2], h[3], h[4][-110:]))
    for k in stale:
        print('  STALE %s %s %s' % k)
    return 1 if (hits or stale) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
