#!/usr/bin/env python3
"""What makes a spoken sentence unfit to record.

The spoken layer is read aloud, so a sentence has to stand on its own. On
2026-12-13 the owner read the nine replacement texts for 001-narmr and found every
one of them carrying a broken sentence: a sentence that stopped on «بـ.», a word
repeated twice, «ثم.» alone, «.:» with nothing in front of it, a report opening with
«يذكر أن» after the name had been removed with a quotation, and sentences about the
work itself («لم أضف نصًا غير ما قرأته في المصادر», «الآراء مفصّلة في ثانيًا أدناه»).

None of that is caught by counting sentences: the count stays the same while the
sentences stop being sentences. So the test is on the sentence itself, and it is
shared by the generator (which drops a sentence that fails it) and by
check_sentence_complete.py (which fails the build if one survives).

  from sentence_rules import problems
  problems('وتصفه الموسوعة البريطانية بـ.')   -> ['ends on a dangling word']
"""
import re

# A sentence may not stop on a word that needs something after it.
DANGLING = {'بـ', 'ثم', 'في', 'عن', 'من', 'إلى', 'على', 'أو', 'بصيغة', 'التي', 'الذي',
            'و', 'لا', 'ولم', 'وقد', 'كما', 'حتى', 'بين', 'عند', 'مع', 'أن', 'إن'}

# The verbs that need a named speaker in the same sentence.
REPORT = ('يذكر', 'تذكر', 'يرى', 'ترى', 'يقول', 'تقول', 'ينقل', 'تنقل')

# Sentences about the work instead of about Egypt: the reader is listening to a
# page, not to an editor's note about how the page was made.
BUILD = [
    # Sentences about the work instead of about Egypt. A list of markers, not a pattern:
    # a pattern that matches one phrasing passes the next, and on 2026-12-17 two real cases
    # were invisible because the marker was written differently — one repeated the label
    # inside the sentence, the other said «يستند إلى:» instead of «قراءة الصفحة». A marker
    # missing from this list is a defect the gate lets through, so the list grows here
    # every time a new phrasing is found.
    'قراءة الصفحة', 'خلاصة قراءة', 'قراءتي أنا', 'قراءة سريعة',
    'يستند إلى', 'يستند هذا', 'لم أجد في مصادري', 'لم أجد نصًا', 'لم أجد',
    'فتحتُه', 'فتحته', 'قرأتُه', 'قرأته',
    'لم يُغيَّر', 'لم يغير', 'لم أضف', 'فضّلتُ', 'فضلت', 'لا أستشهد',
    'أدناه', 'في الشرح المصاحب', 'هذه البطاقات',
    'هذا القسم مضاف', 'ميزان الأدلة', 'ما كُتب تحت',
]
# «ثانيًا» on its own is not work-talk: «ويضع نور الدين … ثانيا في الأسرة السادسة»
# counts a king, it does not point at the page's layout. Only ««ثانيًا» أدناه» is.

# Repeats that are not a word written twice. Each is a fact about the text, not a general
# rule, and each one cost a false positive on 2026-12-17:
#   نفر نفر   the king's own name, Nfr-nfr.w-Jtn; "fixing" it deletes a letter
#   بي بي سي  a transliterated name
#   ثلاثة ثلاثة in «موزعة ثلاثة ثلاثة في صفين» is an Arabic distributive, not a stutter
NAME_REPEATS = {('نفر', 'نفر'), ('بي', 'بي')}
DISTRIBUTIVE = {('ثلاثة', 'ثلاثة'), ('اثنان', 'اثنان'), ('اثنين', 'اثنين'),
                ('واحد', 'واحد'), ('اثنتان', 'اثنتان')}

TERMINATORS = '.؟!'
AR = re.compile(r'[\u0621-\u064a]')
WORD = re.compile(r'\S+')

# «سخم رع حر حر ماعت» is a king's name, not a word written twice. The exception is a list
# of names taken from the data itself, never a general rule: a repeat outside those names
# still fails.
_KING_PAIRS = None


def king_pairs():
    global _KING_PAIRS
    if _KING_PAIRS is not None:
        return _KING_PAIRS
    import glob, json, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pairs = set()
    for path in glob.glob(os.path.join(root, 'data/kings/*.json')):
        try:
            d = json.load(open(path, encoding='utf-8'))
        except (ValueError, IOError):
            continue
        if not isinstance(d, dict):
            continue
        names = [d.get('name_ar') or '', d.get('page_title') or '']
        for sec in d.get('sections') or []:
            names.append(sec.get('title') or '')
        for name in names:
            w = WORD.findall(name)
            for a, b in zip(w, w[1:]):
                if a == b:
                    pairs.add((a, b))
    _KING_PAIRS = pairs
    return pairs


ONE_LETTER = re.compile(r'(?:^|\s)[\u0621-\u064a]\.$')


def split_sentences(text):
    """Split on a full stop, except after a one-letter abbreviation.

    «يقول به د. حسين عبد البصير» is one sentence: «د.» opens a name, and splitting there
    leaves «يقول به د.» standing on a fragment. Same for «ف. س.» and «ص.».
    """
    parts = []
    for piece in re.split(r'(?<=[.؟!])\s+', (text or '').strip()):
        if parts and ONE_LETTER.search(parts[-1]):
            parts[-1] = parts[-1] + ' ' + piece
        else:
            parts.append(piece)
    return [p for p in parts if p.strip()]


def problems(sentence, check_quotes=True):
    """Every reason this sentence cannot be read aloud, as short names.

    The quotation check belongs to the section, not to the sentence: a quoted passage
    opens in one sentence and closes in the next, and a script is read as a whole
    section. Pass check_quotes=False and let section_problems judge the pair.
    """
    s = (sentence or '').strip()
    out = []
    if not s:
        return ['empty']
    words = WORD.findall(s)
    bare = s.rstrip(TERMINATORS + '» ').strip()
    last = bare.split()[-1] if bare.split() else ''
    # «وصالح لا.» is an answer in a comparison list; a long sentence stopping at «لا»
    # is still a sentence cut short.
    if last in DANGLING and not (last == 'لا' and len(words) <= 4):
        out.append('ends on a dangling word: %s' % last)
    if s.startswith(':') or ':.' in s or '.:' in s or re.search(r'\.\s*\.', s):
        out.append('a colon or a stop with nothing in front of it')
    names = king_pairs()
    for a, b in zip(words, words[1:]):
        if (a == b and len(a) > 1 and a not in ('لا',) and (a, b) not in names
                and (a, b) not in NAME_REPEATS and (a, b) not in DISTRIBUTIVE):
            out.append('word repeated: %s' % a)
            break
    if check_quotes and s.count('«') != s.count('»'):
        out.append('unbalanced quotation marks')
    for verb in REPORT:
        if re.match(r'^(?:و)?%s\s+(?:أن|إن)\b' % verb, s):
            out.append('a report with no speaker: %s أن' % verb)
            break
    for phrase in BUILD:
        if phrase in s:
            out.append('about the page, not the subject: %s' % phrase)
            break
    # A short sentence is not a defect: «مينا هو نارمر.» is complete and «الأسرة الأولى.»
    # is a label. The real fault is a sentence that stops on a fragment, which is what the
    # dangling-word rule above and the single-letter rule below catch.
    if re.search(r'(?:^|\s)[\u0621-\u064a]\s*[.،]?$', s):
        out.append('ends on a single letter')
    return out


def section_problems(sentences):
    """Faults that only a section can show, as (sentence index, reason) pairs."""
    out = []
    joined = ' '.join(sentences)
    if joined.count('«') != joined.count('»'):
        out.append((None, 'the section opens a quotation and does not close it'))
    for i in range(len(sentences) - 1):
        here, nxt = sentences[i].strip(), sentences[i + 1].strip()
        if re.search(r'«\S+\.\s*$', here) and re.match(r'^\S+»', nxt):
            out.append((i, 'a name split by a full stop: %s / %s' % (here[-24:], nxt[:24])))
    return out
