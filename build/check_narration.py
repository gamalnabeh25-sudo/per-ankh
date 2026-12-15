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
# «وص234» slips past BARE_CIT's lookbehind because the conjunction is a letter.
BARE_CIT_W = re.compile(r'\u0648(?:ص|ج|صفحة)\s*[\d\u0660-\u0669]+(?:\s*[-\u2013]\s*[\d\u0660-\u0669]+)?')

# Four apparatus classes that survived the bracket strip on 2026-12-13 and were
# still being read aloud: the source clause («المصدر: …»), the opinion label
# («رأيه:»), the provenance sentence («الصفحة قائمة على …»), and the volume and
# page spelled out in words («الجزء الثاني، و165»). The user's rule is absolute:
# the audio carries no page number, no volume, no file name, no provenance
# sentence. So these are removed when comparing, and refused outright in a
# narration field.
ORDINALS = ('الأول|الثاني|الثالث|الرابع|الخامس|السادس|السابع|الثامن|التاسع|العاشر|'
            'الحادي عشر|الثاني عشر|الثالث عشر|الرابع عشر')
SRC_CLAUSE = re.compile(r'المصدر\s*:\s*[^.]*\.')
OPINION_LABEL = re.compile(r'\s*رأيه\s*:\s*')
PAGE_PROV = re.compile(r'(?:هذه\s+)?الصفحة\s+قائمة\s+على[^.]*\.')
VOL_WORDS = re.compile(r'،\s*الجزء\s+(?:' + ORDINALS + r')\s*،?\s*و[\d\u0660-\u0669]+')
VOL_INLINE = re.compile(r'،\s*الجزء\s+(?:' + ORDINALS + r'|\d+)\s*،?')
LINE_RANGE = re.compile(r'\s*الجزء\s*من\s*السطر\s*\S+\s*إلى\s*\S+')
CHAP_INLINE = re.compile(r'،\s*الفصل\s+(?:' + ORDINALS + r'|\d+)\s*،?')

FORBIDDEN = (
    ('source clause', SRC_CLAUSE),
    ('opinion label', OPINION_LABEL),
    ('provenance sentence', PAGE_PROV),
    ('volume and page in words', VOL_WORDS),
    ('line range', LINE_RANGE),
    ('bare citation', BARE_CIT),
    ('bare citation after waw', BARE_CIT_W),
    ('url or file name', URL_TOKEN),
)

def narration_defects(nar):
    """Apparatus that is still inside a narration field: hard fail, not a warning."""
    out = []
    for name, rx in FORBIDDEN:
        for m in rx.finditer(nar or ''):
            out.append((name, (nar[max(0, m.start() - 40):m.end() + 20]).strip()))
    return out

# A parenthesis is apparatus only when it holds a number or a Latin letter:
# «(ص24)», «(ج1 ص217)», «(Rec. Trav. XXI (1889) ص12-21)». A parenthesis that is
# pure Arabic is a gloss the listener needs, not apparatus: «(صان الحجر)» tells
# the listener where Tanis is today, and «(الكاب)» where Elkab is. The blanket
# strip removed those and made the audio say less than the page. Decided by the
# reader on 2026-12-15: the audio script must match the text, and the gloss is
# part of the text.
APPARATUS_PAREN = re.compile(r'[\d\u0660-\u0669A-Za-z]')
GLOSS_EXEMPT = re.compile(r'^\s*(?:الفصل|الجزء|الباب)\b')


def strip_citation_parens(t):
    """Remove the parentheses that are apparatus, keep the ones that are glosses."""
    out, buf, depth = [], [], 0
    for ch in t:
        if ch == '(':
            if depth == 0:
                buf = []
                depth = 1
                continue
            depth += 1
            buf.append(ch)
        elif ch == ')' and depth:
            depth -= 1
            if depth == 0:
                span = ''.join(buf)
                if APPARATUS_PAREN.search(span) or GLOSS_EXEMPT.match(span):
                    continue                      # apparatus: gone
                out.append('(' + span + ')')      # gloss: kept with its brackets
            else:
                buf.append(ch)
        elif depth:
            buf.append(ch)
        else:
            out.append(ch)
    if depth:                                     # unbalanced: put it back as it was
        out.append('(' + ''.join(buf))
    return ''.join(out)


def clean(t):
    t = strip_citation_parens(t)           # (ص24), (ج1 ص217) go; (صان الحجر) stays
    t = strip_nested(t, '[', ']')          # bracketed notes
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s+([.،؛:!؟»])', r'\1', t)
    t = re.sub(r'«\s+', '«', t)
    t = SRC_CLAUSE.sub(' ', t)
    t = PAGE_PROV.sub(' ', t)
    t = LINE_RANGE.sub(' ', t)
    t = VOL_WORDS.sub(' ', t)
    t = VOL_INLINE.sub('، ', t)
    t = CHAP_INLINE.sub('، ', t)
    t = OPINION_LABEL.sub(' ', t)
    t = BARE_CIT_W.sub('', t)
    t = BARE_CIT.sub('', t)
    t = URL_TOKEN.sub(' ', t)
    t = ' '.join(x for x in re.split(r'(?<=[.؟!])\s+', t) if not ISNAD.match(x.strip()))
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s+([.،؛:!؟»])', r'\1', t)
    return t.strip()

def check_file(path):
    d = json.load(open(path, encoding='utf-8'))
    bad, sections, defects = [], 0, []
    for s in d.get('sections') or []:
        raw = s.get('narration') or ''
        for name, frag in narration_defects(raw):
            defects.append((s.get('id'), name, frag))
        nar = clean(raw)
        if not nar:
            continue
        sections += 1
        for i, p in enumerate(s.get('paragraphs') or []):
            text = clean(p.get('text') or '')
            if len(text) >= MIN_LEN and text not in nar:
                bad.append((s.get('id'), i, text[:90]))
    return sections, bad, defects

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
        _sections, bad, _defects = check_file(f.name)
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
    hard = []
    for p in paths:
        sections, bad, defects = check_file(p)
        total += sections
        if bad:
            flagged += 1
            rows.append((os.path.basename(p), sections, bad))
        if defects:
            hard.append((os.path.basename(p), defects))
    for name, sections, bad in rows:
        print('WARN %-34s %d of %d sections differ' % (name, len(bad), sections))
        for sid, i, text in bad:
            print('       section %-5s paragraph %-2d  %s' % (sid, i, text))
    for name, defects in hard:
        print('FAIL %-34s apparatus inside the narration field' % name)
        for sid, kind, frag in defects:
            print('       section %-5s %-26s %s' % (sid, kind, frag[:90]))
    print('\n%d sections checked, %d files with a narration that is not the paragraph text minus the apparatus, '
          '%d files with apparatus still spoken' % (total, flagged, len(hard)))
    return 1 if hard or (strict and flagged) else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
