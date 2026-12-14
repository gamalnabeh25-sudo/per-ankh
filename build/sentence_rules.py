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
BUILD = ['لم يُغيَّر', 'لم يغير', 'لم أضف', 'فضّلتُ', 'فضلت', 'لا أستشهد',
         'أدناه', 'في الشرح المصاحب', 'هذه البطاقات',
         'هذا القسم مضاف', 'قراءة الصفحة', 'قراءتي أنا للمصادر', 'ميزان الأدلة',
         'ما كُتب تحت']
# «ثانيًا» on its own is not work-talk: «ويضع نور الدين … ثانيا في الأسرة السادسة»
# counts a king, it does not point at the page's layout. Only ««ثانيًا» أدناه» is.

TERMINATORS = '.؟!'
AR = re.compile(r'[\u0621-\u064a]')
WORD = re.compile(r'\S+')


def split_sentences(text):
    parts = re.split(r'(?<=[.؟!])\s+', (text or '').strip())
    return [p for p in parts if p.strip()]


def problems(sentence):
    """Every reason this sentence cannot be read aloud, as short names."""
    s = (sentence or '').strip()
    out = []
    if not s:
        return ['empty']
    words = WORD.findall(s)
    bare = s.rstrip(TERMINATORS + '» ').strip()
    last = bare.split()[-1] if bare.split() else ''
    if last in DANGLING:
        out.append('ends on a dangling word: %s' % last)
    if s.startswith(':') or ':.' in s or '.:' in s or re.search(r'\.\s*\.', s):
        out.append('a colon or a stop with nothing in front of it')
    for a, b in zip(words, words[1:]):
        if a == b and len(a) > 1 and a not in ('لا',):
            out.append('word repeated: %s' % a)
            break
    if s.count('«') != s.count('»'):
        out.append('unbalanced quotation marks')
    for verb in REPORT:
        if re.match(r'^(?:و)?%s\s+(?:أن|إن)\b' % verb, s):
            out.append('a report with no speaker: %s أن' % verb)
            break
    for phrase in BUILD:
        if phrase in s:
            out.append('about the page, not the subject: %s' % phrase)
            break
    if len(words) < 4:
        out.append('too short to be a sentence (%d words)' % len(words))
    return out
