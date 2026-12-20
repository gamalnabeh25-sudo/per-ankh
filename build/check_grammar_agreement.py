#!/usr/bin/env python3
"""Agreement between a subject and its verb, on every published page.

Two defects, both invisible to a reader following the meaning:

  A. a dual subject (المثالين، التابوتين، الأرضين) with a plural verb
     («المثالين أظهروا» instead of «أظهرا»).
  B. a non-human plural (الأسدين، التماثيل، اللوحات) with a plural verb
     («الأسدين كانوا» instead of «كانت»).

Both read fine and both are wrong, so neither is caught by reading for sense.
Found by hand on 20 Dec: 2 real defects in 185 pages, 81 raw hits — the other
79 were sound masculine plurals (الباحثين، المؤرخين — they take a plural verb
correctly) and names ending in ـون (مانيتون، ويلكنسون — singular). Those are
written down in build/grammar_exceptions.txt with a reason each, so the gate
does not cry wolf on correct lines.

  python3 build/check_grammar_agreement.py            # every page
  python3 build/check_grammar_agreement.py --list     # show every hit
  python3 build/check_grammar_agreement.py --self-test  # must catch the 2 fixed on 20 Dec

Exit 0 = no hit. Exit 1 = a hit, printed as file:line: text.
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCEPTIONS = os.path.join(ROOT, 'build', 'grammar_exceptions.txt')
KNOWN = os.path.join(ROOT, 'build', 'grammar_known_hits.txt')

DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')
TAG = re.compile(r'<[^>]+>')


def strip_marks(s):
    s = DIAC.sub('', s)
    return re.sub(r'[^\u0621-\u064A\s]', ' ', s)


def load_exceptions():
    """token -> reason. A token is exempt only when a line here says why.

    A key of more than one word is a phrase, matched against the words around the
    hit: «المعبودات والملك» is a conjoined subject with a rational member, and a
    single-word exemption for «معبودات» would hide every real hit on that word.
    """
    out = {}
    if not os.path.exists(EXCEPTIONS):
        return out
    for line in open(EXCEPTIONS, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split('|')]
        if len(parts) < 2 or not parts[1]:
            raise SystemExit('grammar_exceptions: a line without a reason: %r' % line)
        key = ' '.join(norm(x) for x in parts[0].split())
        out[key] = parts[1]
    return out


def norm(word):
    """Drop a conjunction and the article, without eating a letter of the word.

    «كانوا» must not become «انوا»: stripping every letter of وفبكل turns a verb
    into a non-word, and a verb that is not recognised as plural is a defect the
    gate then reports as clean. Only و/ف come off freely; ب/ك/ل only when they
    sit in front of the article.
    """
    w = word
    if w[:1] in ('و', 'ف'):
        w = w[1:]
    if w.startswith('ال'):
        w = w[2:]
    elif w.startswith('لل'):
        w = w[2:]
    elif w[:1] in ('ب', 'ك', 'ل') and w[1:3] == 'ال':
        w = w[3:]
    return w


def load_known():
    """'page | subject + verb' -> reason. A line here is a hit we read and kept."""
    out = {}
    if not os.path.exists(KNOWN):
        return out
    for line in open(KNOWN, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split('|')]
        if len(parts) < 3 or not parts[2]:
            raise SystemExit('grammar_known_hits: a line without a reason: %r' % line)
        out['%s | %s' % (parts[0], parts[1])] = parts[2]
    return out


def is_plural_verb(tok):
    # past plural: ...وا (أظهروا، استعانوا، بنوا) — three letters or more of stem
    if tok.endswith('وا') and len(tok) >= 5:
        return True
    # present plural: ي...ون / ت...ون (يذكرون، يستعملون)
    if re.match(r'^[يت].{2,}ون$', tok):
        return True
    return False


def is_dual_subject(core):
    if len(core) < 5:
        return False
    if core.endswith('يين'):        # nisba plural: المصريين، اليونانيين
        return False
    return core.endswith('ان') or core.endswith('ين')


def scan_text(text, name, exceptions):
    hits = []
    words = []
    for ln, raw in enumerate(text.split('\n'), 1):
        for w in strip_marks(TAG.sub(' ', raw)).split():
            words.append((ln, raw, w))
    for i, (ln, raw, w) in enumerate(words):
        core = norm(w)
        if core in exceptions:
            continue
        flag = None
        if is_dual_subject(core):
            flag = 'dual'
        elif len(core) >= 5 and core.endswith('ات'):
            flag = 'nonhuman'
        if not flag:
            continue
        window = ' '.join(norm(x[2]) for x in words[i:i + 4])
        if any(' ' in k and k in window for k in exceptions):
            continue
        for j in (1, 2):
            if i + j >= len(words):
                break
            verb = norm(words[i + j][2])
            if is_plural_verb(verb):
                hits.append((name, ln, flag, w, verb,
                             ' '.join(x[2] for x in words[max(0, i - 4):i + j + 4])))
                break
    return hits


def pages():
    for pat in ('*/index.html', '*/*/index.html'):
        for f in sorted(glob.glob(os.path.join(ROOT, pat))):
            rel = os.path.relpath(f, ROOT)
            if rel.split(os.sep)[0] in ('build', 'node_modules', 'audio', 'data', 'sites'):
                continue
            yield rel, f


def main():
    show = '--list' in sys.argv
    if '--self-test' in sys.argv:
        return self_test()
    exceptions = load_exceptions()
    known = load_known()
    seen = set()
    bad = 0
    checked = 0
    for rel, path in pages():
        try:
            text = open(path, encoding='utf-8').read()
        except Exception as e:
            print('UNREADABLE %-46s %s' % (rel, e))
            bad += 1
            continue
        checked += 1
        hits = scan_text(text, rel, exceptions)
        unknown = []
        for name, ln, flag, subj, verb, ctx in hits:
            key = '%s | %s %s' % (os.path.dirname(rel), subj, verb)
            if key in known:
                seen.add(key)
                continue
            unknown.append((name, ln, flag, subj, verb, ctx))
        if unknown:
            bad += 1
            for name, ln, flag, subj, verb, ctx in unknown:
                print('AGREEMENT %s:%d  %s + %s  [%s]  %s'
                      % (name, ln, subj, verb, flag, ctx[:150 if show else 90]))
    stale = [k for k in known if k not in seen]
    for k in sorted(stale):
        print('STALE %s  (%s)' % (k, known[k]))
    print('grammar_agreement: %d pages · %d with an unexplained hit · %d exceptions · %d known'
          % (checked, bad, len(exceptions), len(known)))
    return 1 if bad or stale else 0


def self_test():
    """The two defects fixed on 20 Dec must still be caught, from the old bytes."""
    cases = [
        ('33e98f18', 'dynasties/03-alasrh-althalthh/index.html', 'أظهروا'),
        ('33e98f18', 'kings/054-kams/index.html', 'كانوا'),
    ]
    exceptions = load_exceptions()
    ok = True
    for rev, path, want in cases:
        try:
            text = subprocess.check_output(['git', '-C', ROOT, 'show', '%s:%s' % (rev, path)],
                                           text=True, encoding='utf-8')
        except Exception as e:
            print('SELF-TEST cannot read %s:%s (%s)' % (rev, path, e))
            ok = False
            continue
        hits = scan_text(text, path, exceptions)
        found = [h for h in hits if h[4] == want]
        print('SELF-TEST %-44s %s' % (path, 'caught %s' % want if found else 'MISSED %s' % want))
        ok = ok and bool(found)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
