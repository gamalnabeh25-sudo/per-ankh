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

With --baseline, the list is a contract instead of a report:

  python3 build/check_narration.py --baseline build/known_narration_defects.txt

  [POLICY] <file>                             a policy paragraph, not a defect
  [DEBT]   <file> | owner: <id> | by: <date>  a real difference, with a deadline

A file that differs and is not on the list FAILS. A [DEBT] line past its date FAILS.
A line whose file no longer differs prints STALE and can be deleted. Without --baseline
the script keeps its old behaviour: report and exit 0 unless the narration itself has
apparatus in it.

  python3 build/check_narration.py [--strict] [--self-test] [paths...]
"""
import glob, json, os, re, sys, time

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

LATIN_TOKEN = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ.'’-]*")


def norm_words(t):
    """clean() plus the two things a voice always changes: a range read aloud, and a bare number."""
    t = clean(t)
    t = re.sub(r'[\u0660-\u0669\d]+', ' ', t)
    t = t.replace('إلى', ' ')
    t = re.sub(r'[–\-—]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


CONNECTOR = {'و', 'أو', 'ثم', 'كما', 'كذلك'}   # words a voice keeps when it drops the names around them


def transliterated_only(text, nar):
    """True when the paragraph and the narration differ only where a Latin name was spoken.

    A narration may write «Wilkinson» as «ويلكنسون»: the name is still there, in letters the
    voice can read. It may not drop it: on 2026-12-13 that is how 084 lost the subjects of two
    verbs, and this gate exists to catch it.

    So the paragraph is cut at each Latin name, the Arabic pieces must appear in the narration in
    order, and the words standing between two pieces must carry as many names as the paragraph
    put there -- either left in Latin letters or spoken as Arabic words. A drop leaves the
    connectors behind and nothing else, and that is what fails. Counting over the whole paragraph
    instead of per gap let a paragraph with several names hide a dropped one; 001-narmr s2 showed
    it on 2026-12-22.
    """
    body, spoken = norm_words(text), norm_words(nar)
    parts = re.split('(%s)' % LATIN_TOKEN.pattern, body)
    pieces, pending = [], []
    for i, part in enumerate(parts):
        if i % 2:                                  # a Latin run
            if len(part) >= 2:                     # a lone letter is a plan marker, not a name
                pending.append(part)
        elif len(part.strip()) >= 8:
            pieces.append((part.strip(), pending))
            pending = []
    if not pieces:
        return True
    pos = 0
    for piece, names in pieces:
        idx = spoken.find(piece, pos)
        if idx < 0:
            return False
        if names:
            gap = spoken[pos:idx]
            have = len(LATIN_TOKEN.findall(gap)) + len([w for w in gap.split() if w not in CONNECTOR])
            if have < len(names):
                return False
        pos = idx + len(piece)
    return True


# ---- fidelity: the rule this gate is moving to (decided 23 Dec 2026) ----
#
# The old rule asked the narration to BE the paragraph text with the apparatus removed, so a
# writer who wrote for the ear failed it and a writer who copied the page passed. 305 of 1291
# sections on 00998152 were the page copied word for word, «(قسم 2)» and «هذا القسم» included.
#
# The rule now is fidelity: every number the narration speaks has to exist in the section's
# own text, and the number it attaches to a word has to be a number the page attaches to that
# same word. A spoken rewrite passes; a spoken invention fails; a spoken contradiction fails.
# Numbers are the measurable half of «every piece of information»: a name or a claim with no
# number in it is not covered yet, and this docstring says so rather than pretending.
# A unit is the word after a number. These are grammar, not measure: a number followed by
# «من» or «في» says nothing about which quantity it belongs to.
UNIT_STOP = set('من في على إلى عن أن إن ثم قد كان مع بعد قبل بين'.split())

from number_normalization import normalize_numbers  # noqa: E402

# The digits are the site's own problem, not this gate's: 9 pages are Arabic-Indic, 125 are
# Latin, 14 are mixed, and the renderer changes the form on rebuild. normalize_numbers is the
# shared answer, so a date written «٨٧٤-٨٥٠» and the same date spoken as «874-850» compare
# equal here for the same reason they compare equal in check_content_diff.
NUM = re.compile(r'[\d\u0660-\u0669]+(?:\s*[-\u2013]\s*[\d\u0660-\u0669]+)?')


def spoken_numbers(text):
    return list(normalize_numbers(text or '')[1])


def endpoints(nums):
    """A range and its two ends are the same information, said two ways.

    The page writes «1076-1052» and the narration says «1076» and «1052» as two numbers; the
    first fidelity run called that a missing number on 084-smnds s1, and the mirror case on
    087-awsrkwn-althany s5. Both were this, not a defect.
    """
    out = set(nums)
    for n in nums:
        if '-' in n:
            a, b = n.split('-', 1)
            out.add(a)
            out.add(b)
    return out


def fidelity(section):
    """(missing, contradictions) for one section. Both empty means the narration is faithful.

    missing: a number spoken that the section's text never carries.
    contradiction: the narration attaches number N to word W, the page attaches a different
    number to the same W, and N is not one of them.
    """
    # Raw text on both sides, NOT clean(). clean() strips any parenthesis holding digits,
    # because that is how a citation looks - and a date range in parentheses looks the same
    # way. On 087-awsrkwn-althany s5 that deleted «(874-850 ق.م)» from the body and made the
    # narration look like it invented a date the page carries. The apparatus a listener must
    # not hear is checked by narration_defects(); this function compares information.
    body = ' '.join(p.get('text') or '' for p in (section.get('paragraphs') or []))
    nar = section.get('narration') or ''
    if not clean(nar):
        return None
    body_nums = set(spoken_numbers(body))
    missing = [n for n in spoken_numbers(nar) if n not in body_nums]
    # The unit that follows the number is the load-bearing part: «2600 مترا» against a page
    # that says «60 مترا» is the same measure with a different value. Looking at the word
    # BEFORE the number missed it (the page says «ارتفاع الهرم 60» and the narration says
    # «ارتفاعه 2600»), and the first version of this check passed that case.
    by_unit = {}
    for m in NUM.finditer(body):
        tail = body[m.end():].split()
        if not tail:
            continue
        unit = tail[0].strip('«»"\'()،؛:.!؟')
        if len(unit) < 3 or unit in UNIT_STOP:
            continue
        by_unit.setdefault(unit, set()).update(spoken_numbers(m.group(0)))
    contradictions = []
    for m in NUM.finditer(nar):
        tail = nar[m.end():].split()
        if not tail:
            continue
        unit = tail[0].strip('«»"\'()،؛:.!؟')
        seen = by_unit.get(unit)
        nums = spoken_numbers(m.group(0))
        if seen and not (set(nums) & seen):
            contradictions.append((unit, nums[0] if nums else '', sorted(seen)[0]))
    return missing, contradictions


def check_file(path):
    d = json.load(open(path, encoding='utf-8'))
    bad, benign, sections, defects = [], [], 0, []
    silent = 0          # sections with no narration at all: nothing to compare, so nothing is proved
    for s in d.get('sections') or []:
        raw = s.get('narration') or ''
        for name, frag in narration_defects(raw):
            defects.append((s.get('id'), name, frag))
        nar = clean(raw)
        if not nar:
            silent += 1
            continue
        sections += 1
        for i, p in enumerate(s.get('paragraphs') or []):
            text = clean(p.get('text') or '')
            if len(text) < MIN_LEN or text in nar:
                continue
            if transliterated_only(p.get('text') or '', raw):
                benign.append((s.get('id'), i, text[:90]))
            else:
                bad.append((s.get('id'), i, text[:90]))
    return sections, bad, defects, benign, silent


BIBLIO = 'refs'   # the bibliography section narrates one policy sentence on purpose, not its list


def refs_only(bad):
    """True when every difference in this file sits in the bibliography section."""
    return bool(bad) and all(sid == BIBLIO for sid, _i, _t in bad)

def self_test():
    """Two synthetic sections: one compliant, one with the subject stripped."""
    import tempfile
    good = {'slug': 't-good', 'sections': [{'id': 's1', 'narration': 'يقول سليم حسن إن زوسر بنى هرما. ويقول صالح إنه أول من بنى مقبرتين.',
            'paragraphs': [{'text': 'يقول سليم حسن إن زوسر بنى هرما (ج1 ص217).'}, {'text': 'ويقول صالح إنه أول من بنى مقبرتين (ص154).'}]}]}
    gutted = {'slug': 't-gutted', 'sections': [{'id': 's5', 'narration': 'أصله غير محسوم: تقول إنه من أهل الدلتا، و تقول إنه غير مؤكد.',
              'paragraphs': [{'text': 'أصله غير محسوم: Britannica تقول إنه من أهل الدلتا، وUCL تقول إنه غير مؤكد.'}]}]}
    # One of three names dropped while the other two were spoken: the paragraph-level count
    # passed this on 2026-12-22, the per-gap count must not.
    partial = {'slug': 't-partial', 'sections': [{'id': 's7', 'narration':
                'نسب المقبرة إلى نارمر وفق ويلكنسون، وقال بيتري إنها لمالكها الأصلي وليس لغيره.',
                'paragraphs': [{'text': 'نسب المقبرة إلى نارمر وفق Wilkinson، وقال Petrie إنها لمالكها الأصلي وليس لغيره، وخالفه Kaiser.'}]}]}
    ok = True
    for name, doc, want in (('compliant narration', good, 0), ('source names stripped', gutted, 1),
                            ('one name of three dropped', partial, 1)):
        f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        json.dump(doc, f, ensure_ascii=False); f.close()
        _sections, bad, _defects, _benign, _silent = check_file(f.name)
        os.unlink(f.name)
        got = 1 if bad else 0
        print('%-4s %-28s flagged %d (wanted %d)' % ('PASS' if got == want else 'FAIL', name, got, want))
        ok = ok and got == want
    # The fidelity rule's three cases. The negative one is the reason the rule exists, and
    # the contradiction case is the one a first version of this check passed by accident:
    # the page said «ارتفاع الهرم 60 مترا» and the narration said «ارتفاعه 2600 مترا», and
    # comparing the word before the number found no match at all.
    page = 'ارتفاع الهرم 60 مترا، وقد بناه سنفرو نحو 2600 قبل الميلاد، وفي وسطه غرفة دفن واحدة.'
    fid = (
        ('faithful spoken rewrite', 'قبل أربعة آلاف سنة، بنى سنفرو هرما ارتفاعه 60 مترا، وجوّه غرفة دفن واحدة.', 0, 0),
        ('narration invents a number', 'بنى سنفرو هرما ارتفاعه 75 مترا، وجوّه غرفة دفن واحدة.', 1, 1),
        ('narration contradicts the page', 'بنى سنفرو هرما ارتفاعه 2600 مترا، وجوّه غرفة دفن واحدة.', 0, 1),
    )
    for name, nar, want_missing, want_contra in fid:
        sec = {'id': 's1', 'paragraphs': [{'text': page}], 'narration': nar}
        missing, contra = fidelity(sec)
        got = (1 if missing else 0, 1 if contra else 0)
        want = (want_missing, want_contra)
        print('%-4s %-28s missing/contradiction %s (wanted %s)'
              % ('PASS' if got == want else 'FAIL', name, got, want))
        ok = ok and got == want
    return 0 if ok else 1

KNOWN = os.path.join(ROOT, 'build', 'known_narration_defects.txt')


def load_baseline(path, strict):
    """Files whose narration differs, written down by hand, never inferred.

        [POLICY] <file>
        [DEBT]   <file> | owner: <todo-id or agent-id> | by: YYYY-MM-DD

    A [POLICY] line is a source-policy paragraph, not a defect, so it carries no date.
    A [DEBT] line is a real difference and must carry both owner and by. A [DEBT] line
    past its by date is reported BASELINE EXPIRED and dropped, so the file counts as new
    and the gate fails on it. A [DEBT] line without owner or by is BASELINE UNOWNED and,
    with --strict-baseline, dropped the same way.
    """
    known = {}
    expired = {}
    today = time.strftime('%Y-%m-%d')
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        m = re.match(r'\[(POLICY|DEBT)\]\s+(\S+)(.*)$', line)
        if not m:
            print('BASELINE UNREADABLE line %d: %s' % (n, line[:70]))
            continue
        kind, name, rest = m.group(1), m.group(2), m.group(3)
        fields = dict((k, v.strip()) for k, v in re.findall(r'(owner|by|paragraphs|chars)\s*:\s*([^|]+)', rest))
        owner, by = fields.get('owner', ''), fields.get('by', '')
        def num(key):
            v = fields.get(key, '')
            return int(v) if v.isdigit() else None
        paras, chars = num('paragraphs'), num('chars')
        if kind == 'DEBT':
            if by and by < today:
                print('BASELINE EXPIRED %-42s by: %s  owner: %s' % (name, by, owner or '(none)'))
                expired[name] = by
                continue
            if not owner or not by:
                print('BASELINE UNOWNED %-42s no owner/by: a defect nobody has taken' % name)
                if strict:
                    continue
        known[name] = (kind, owner, by, n, paras, chars)
    return known, expired


# Speech for the ear does not say «this section» or «(قسم 2)»: those point at the page. The
# fidelity rule below does not fail on them (a copy is faithful), so they are counted and
# printed here as their own measure — the original complaint of 22 Dec 2026, kept visible
# instead of being dropped when the rule changed.
PAGE_SPEAK = re.compile(r'\(قسم[^)]{0,8}\)|هذا القسم|هذه الصفحة|القسم (?:التالي|السابق)|'
                        r'كما (?:قلنا|ذكرنا)|في هذا (?:الجزء|الفصل)')


def fidelity_pass(paths):
    """Report the fidelity rule across the tree. Unit: one section with a narration."""
    checked = silent = 0
    missing_rows, contra_rows, page_speak = [], [], []
    for p in paths:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('sections') or []:
            r = fidelity(s)
            if r is None:
                silent += 1
                continue
            checked += 1
            missing, contra = r
            hit = PAGE_SPEAK.search(clean(s.get('narration') or ''))
            if hit:
                page_speak.append((os.path.basename(p), s.get('id'), hit.group(0)))
            if missing:
                missing_rows.append((os.path.basename(p), s.get('id'), missing))
            if contra:
                contra_rows.append((os.path.basename(p), s.get('id'), contra))
    for name, sid, missing in missing_rows[:20]:
        print('FAIL %-34s section %-5s speaks %d number(s) the page never carries: %s'
              % (name, sid, len(missing), ', '.join(missing[:6])))
    if len(missing_rows) > 20:
        print('     ... and %d more file(s)' % (len(missing_rows) - 20))
    for name, sid, contra in contra_rows[:20]:
        w, n, page = contra[0]
        print('FAIL %-34s section %-5s says «%s %s» where the page says «%s %s»'
              % (name, sid, w, n, w, page))
    if len(contra_rows) > 20:
        print('     ... and %d more file(s)' % (len(contra_rows) - 20))
    print('fidelity: %d of %d section(s) carry a number the page does not · %d section(s) '
          'contradict the page · %d section(s) with no narration, not compared'
          % (len(missing_rows), checked, len(contra_rows), silent))
    print('page-speak: %d section(s) narrate the page instead of the subject (%s) - printed, '
          'not failed: a copy is faithful, and this is the ear problem, not a fidelity one'
          % (len(page_speak), ', '.join(sorted(set(x[2] for x in page_speak))) or 'none'))
    print('definition: one section with a narration; a number spoken must exist in the section '
          'text, and the number attached to a word must be one the page attaches to that word')
    return 1 if (missing_rows or contra_rows) else 0


def main(argv):
    if '--self-test' in argv:
        return self_test()
    strict = '--strict' in argv
    baseline = None
    rest = []
    i = 0
    while i < len(argv):
        if argv[i] == '--baseline':
            baseline = argv[i + 1] if i + 1 < len(argv) else None
            i += 2
            continue
        if argv[i].startswith('--baseline='):
            baseline = argv[i].split('=', 1)[1]
            i += 1
            continue
        rest.append(argv[i])
        i += 1
    strict_base = '--strict-baseline' in argv
    known, expired_debt = load_baseline(baseline, strict_base) if baseline else ({}, {})
    paths = [a for a in rest if not a.startswith('--')]
    if not paths:
        paths = sorted(p for p in glob.glob(os.path.join(ROOT, 'data/kings/*.json'))
                       if not p.endswith(('index.json', 'old-kingdom.json')) and '.images.' not in p)
    if '--fidelity' in argv:
        return fidelity_pass(paths)
    total = flagged = 0
    benign_total = 0
    silent_total = 0
    rows = []
    hard = []
    for p in paths:
        sections, bad, defects, benign, silent = check_file(p)
        total += sections
        benign_total += len(benign)
        silent_total += silent
        if benign:
            print('NOTE %-34s %d paragraph(s) differ only in Latin names, digits or ranges'
                  % (os.path.basename(p), len(benign)))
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
    differ_sections = set((name, sid) for name, _s, bad in rows for sid, _i, _t in bad)
    real_sections = set((name, sid) for name, _s, bad in rows for sid, _i, _t in bad if sid != BIBLIO)
    policy_files = sum(1 for _n, _s, bad in rows if refs_only(bad))
    print('\n%d section(s) compared · %d section(s) differ after cleaning · %d section(s) with a real contradiction'
          % (total, len(differ_sections), len(real_sections)))
    print('%d section(s) with no narration, not compared · %d file(s) differ · %d of them only in the bibliography section · %d paragraph(s) differ only in Latin names, digits or ranges · %d file(s) with apparatus still spoken'
          % (silent_total, flagged, policy_files, benign_total, len(hard)))

    if '--write-counts' in argv:
        # The gate writes its own numbers, so the baseline is never filled in by a second parser
        # that could disagree with the one that reads it.
        for name, sections, bad in sorted(rows):
            print('%s|%d|%d' % (name, len(bad), sum(len(t) for _, _, t in bad)))
        return 0

    if not baseline:
        # No baseline means nothing is approved: a file that differs is a failure, not a note.
        return 1 if (hard or flagged) else 0

    # The contract: the debt is written down, anything new stops the publish.
    #
    # A file name alone is a counter, not a guard: a file already on the list could grow a
    # hundred more differing paragraphs and the gate would still say «on the list». So the
    # line carries the count it was written with, and a file that grew fails even though its
    # name is on the list. A file that shrank prints STALE-SMALLER: improvement is allowed,
    # silence about it is not.
    flagged_names = set(name for name, _, _ in rows)
    measured = {name: (len(bad), sum(len(t) for _, _, t in bad)) for name, _, bad in rows}
    new_files = sorted(flagged_names - set(known) - set(expired_debt))
    stale = sorted(set(known) - flagged_names)
    grew = []
    shrank = []
    for name in sorted(flagged_names & set(known)):
        _, _, _, _, paras, chars = known[name]
        now_p, now_c = measured[name]
        if paras is not None and now_p > paras:
            grew.append((name, paras, now_p, chars, now_c))
        elif chars is not None and now_c > chars:
            grew.append((name, paras if paras is not None else 0, now_p, chars, now_c))
        elif paras is not None and now_p < paras:
            shrank.append((name, paras, now_p))
    for name in new_files:
        print('FAIL %-40s narration differs and is not on the baseline list' % name)
    for name, was, now, was_c, now_c in grew:
        print('FAIL %-40s grew: %d -> %d differing paragraphs, %d -> %d characters'
              % (name, was, now, was_c or 0, now_c))
    for name, was, now in shrank:
        print('SMALLER %-37s %d differing paragraphs now, the list says %d: renew the line'
              % (name, now, was))
    for name in sorted(set(expired_debt) & flagged_names):
        print('FAIL %-40s [DEBT] expired on %s: fix it or renew the date' % (name, expired_debt[name]))
    for name in stale:
        print('STALE %-39s no longer differs: drop the line' % name)
    print('narration guard: %d files differ | %d on the list (%d policy, %d debt) | %d new | %d grew | %d stale%s'
          % (len(flagged_names), len(known),
             sum(1 for v in known.values() if v[0] == 'POLICY'),
             sum(1 for v in known.values() if v[0] == 'DEBT'),
             len(new_files), len(grew), len(stale), ' (stale fails)' if strict_base else '')
          + (' | %d debt expired' % len(set(expired_debt) & flagged_names) if expired_debt else ''))
    if hard or new_files or grew or (set(expired_debt) & flagged_names):
        return 1
    if strict_base and stale:
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
