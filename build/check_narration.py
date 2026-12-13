#!/usr/bin/env python3
"""Check that narration is the page's text with the citation apparatus removed.

The rule: narration is the section's paragraph text with the inline apparatus
taken out (page numbers, «(ص24)», bracketed notes) and nothing else changed. A
source name inside a sentence stays, because it is part of the sentence. So
each paragraph, once its parentheticals are stripped, must appear in the
narration. A section that fails this had its narration rewritten rather than
cleaned: on 2026-12-13 084-smnds lost the subjects of two verbs that way
(«تذكر أنه... وتذكر أن...»), and no other check could see it.

Differences are reported, not failed, because a paragraph is sometimes
deliberately left out of the narration (a note about which pages were read
aloud, for instance). Read the list; do not assume it is clean.

  python3 build/check_narration.py [--strict] [--self-test] [paths...]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_LEN = 40   # shorter fragments match by accident and prove nothing

def strip_nested(t, open_ch, close_ch):
    """Remove every bracketed span, including nested ones.

    A flat regex fails on a citation like «(Rec. Trav. XXI (1889) ص12-21)»: it
    stops at the first close and leaves «ص12-21)» behind, which then looks like
    a narration that dropped something. On 2026-12-13 that is what made
    086-shwshnq-alawl s10 and s15 look like narration faults when the data was
    right and this function was wrong.
    """
    out, depth = [], 0
    for ch in t:
        if ch == open_ch:
            depth += 1
        elif ch == close_ch and depth:
            depth -= 1
        elif depth == 0:
            out.append(ch)
    return ''.join(out)

# A citation is apparatus wherever it sits, not only inside brackets: «يقول صالح
# ص155 إن...» reads the page number aloud just as «(ص155)» does. The lookbehind is
# load-bearing -- without it the «ج» at the end of «الخروج» matches and the date
# that follows is eaten. That happened once, on 2026-12-13, before it was added.
BARE_CIT = re.compile(r'(?<![\u0621-\u064a])(?:ج|ص|صفحة|ملف)\s*[\d\u0660-\u0669]+(?:\s*[-\u2013]\s*[\d\u0660-\u0669]+)?')
# A provenance sentence is apparatus whole, so it is removed whole: a listener
# gains nothing from which edition and which pages were read as images.
# A file name or a URL is apparatus too: the rule is that the spoken field carries no
# page number, no volume, no file name. Same 2026-12-13 decision as BARE_CIT.
URL_TOKEN = re.compile(r'\s*\S*\.(?:de|com|org|net|gov|edu|io)\S*\s*|/[\w/-]+/')
ISNAD = re.compile(r'^هذه الصفحة (?:مبنية|قائمة)[^.]+\.$')

def clean(t):
    t = strip_nested(t, '(', ')')          # (ص24), (ج1 ص217), (Rec. Trav. XXI (1889) ص12-21)
    t = strip_nested(t, '[', ']')          # bracketed notes
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s+([.،؛:!؟»])', r'\1', t)
    t = re.sub(r'«\s+', '«', t)
    t = BARE_CIT.sub('', t)
    t = URL_TOKEN.sub(' ', t)
    t = ' '.join(x for x in re.split(r'(?<=[.؟!])\s+', t) if not ISNAD.match(x.strip()))
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s+([.،؛:!؟»])', r'\1', t)
    return t.strip()

def check_file(path):
    d = json.load(open(path, encoding='utf-8'))
    bad, sections = [], 0
    for s in d.get('sections') or []:
        nar = clean(s.get('narration') or '')
        if not nar:
            continue
        sections += 1
        for i, p in enumerate(s.get('paragraphs') or []):
            text = clean(p.get('text') or '')
            if len(text) >= MIN_LEN and text not in nar:
                bad.append((s.get('id'), i, text[:90]))
    return sections, bad

def self_test():
    """Two synthetic sections: one compliant, one with the subject stripped."""
    import tempfile
    good = {'slug': 't-good', 'sections': [{'id': 's1', 'narration': 'يقول سليم حسن إن زوسر بنى هرما. ويقول صالح إنه أول من بنى مقبرتين.',
            'paragraphs': [{'text': 'يقول سليم حسن إن زوسر بنى هرما (ج1 ص217).'}, {'text': 'ويقول صالح إنه أول من بنى مقبرتين (ص154).'}]}]}
    gutted = {'slug': 't-gutted', 'sections': [{'id': 's5', 'narration': 'أصله غير محسوم: تقول إنه من أهل الدلتا، و تقول إنه غير مؤكد.',
              'paragraphs': [{'text': 'أصله غير محسوم: Britannica تقول إنه من أهل الدلتا، وUCL تقول إنه غير مؤكد.'}]}]}
    ok = True
    for name, doc, want in (('compliant narration', good, 0), ('source names stripped', gutted, 1)):
        f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(doc, f, ensure_ascii=False); f.close()
        _sections, bad = check_file(f.name)
        os.unlink(f.name)
        got = 1 if bad else 0
        print('%-4s %-28s flagged %d (wanted %d)' % ('PASS' if got == want else 'FAIL', name, got, want))
        ok = ok and got == want
    return 0 if ok else 1

def main(argv):
    if '--self-test' in argv:
        return self_test()
    strict = '--strict' in argv
    paths = [a for a in argv if not a.startswith('--')]
    if not paths:
        paths = sorted(p for p in glob.glob(os.path.join(ROOT, 'data/kings/*.json'))
                       if not p.endswith(('index.json', 'old-kingdom.json')) and '.images.' not in p)
    total = flagged = 0
    rows = []
    for p in paths:
        sections, bad = check_file(p)
        total += sections
        if bad:
            flagged += 1
            rows.append((os.path.basename(p), sections, bad))
    for name, sections, bad in rows:
        print('WARN %-34s %d of %d sections differ' % (name, len(bad), sections))
        for sid, i, text in bad:
            print('       section %-5s paragraph %-2d  %s' % (sid, i, text))
    print('\n%d sections checked, %d files with a narration that is not the paragraph text minus the apparatus'
          % (total, flagged))
    return 1 if (strict and flagged) else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
