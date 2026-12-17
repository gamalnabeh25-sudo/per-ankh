#!/usr/bin/env python3
"""Build the spoken layer: the audio script for a page, with the page's apparatus out.

A page carries things a listener cannot use: catalogue numbers (JE 36143, KV 34),
English book titles, quoted English sentences, citation brackets, the editor's
notes about what he could not check, and internal headings. Reading them aloud
produced clips that opened with «موثق.» or said «المصدر. موسوعة مصر القديمة،
الجزء الثاني» in a microphone.

So the spoken text is built here, from the same data the page is built from, and
the page is not touched. The rule this layer exists to satisfy: no Latin letter
survives into a spoken string. Anything that still has one is reported, not
guessed at.

  python3 build/gen_spoken.py [--report /path.csv] [--check]
"""
import glob, json, os, re, sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data/narration/spoken')
MAP = json.load(open('/tmp/name_map.json', encoding='utf-8')) if os.path.exists('/tmp/name_map.json') else {}

LATIN = re.compile(r'[A-Za-zÀ-ÖØ-öø-ÿ]')
OPINION_LABEL = re.compile(r'^(?:رأيه|رأيها|رأيهما)\s*:\s*')
ARABIC = re.compile(r'[\u0621-\u064a]')

# English that shows up inside Arabic sentences: translate it, do not drop it.
ENGLISH = [
    (r'most scholars', 'أغلب العلماء'),
    (r'\bsome scholars\b', 'بعض العلماء'),
    (r'\bscholars\b', 'العلماء'),
    (r'\breigned\b', 'حكم'),
    (r'\blegendary\b', 'أسطوري'),
    (r'\bbce\b', 'قبل الميلاد'),
    (r'\bb\.c\.e\.?\b', 'قبل الميلاد'),
    (r'\bpontoon\b', 'مركبة عائمة'),
    (r'\btomb of\b', 'مقبرة'),
    (r'\bmay\b', 'قد'),
    (r'\bsome\b', 'بعض'),
    (r'\bmost\b', 'أغلب'),
    (r'\band\b', 'و'),
    (r'\bThe\b', ''),
    (r'\bAncient Egypt\b', 'مصر القديمة'),
    (r'\bEgypt\b', 'مصر'),
    (r'\bEgyptian\b', 'المصرية'),
    (r'\btomb\b', 'المقبرة'),
    (r'\bSite\b', 'الموقع'),
    (r'\bWorld History Encyclopedia\b', 'موسوعة تاريخ العالم'),
]

# Names of sites and databases are subjects in these sentences: «وEBSCO تقول إن…»,
# «حسب BBC», «يذكر UCL أن…». Deleting them left a verb with no subject, which is
# worse than a Latin letter because a listener cannot tell something is missing.
# So each one is replaced with the Arabic the site itself uses for it, and a name
# with no Arabic form on the site is KEPT AS IT IS and listed for review.
SITE_AR = {
    'UCL': 'جامعة لندن',            # the site's own words, 205 times
    'UCLA': 'جامعة كاليفورنيا',      # the site's own words: «موسوعة جامعة كاليفورنيا لعلم المصريات»
    'NMEC': 'المتحف القومي للحضارة المصرية',  # the site's own words, 29 times
    'Reuters': 'رويترز',            # 3 times
    'ScanPyramids': 'سكان بيراميدز',  # 2 times
    'nefershapiland': 'الألماني',   # the page writes «وموقع nefershapiland»
    'Britannica': 'الموسوعة البريطانية',
    'World History Encyclopedia': 'موسوعة تاريخ العالم',
    'Smarthistory': 'سمارتهيستوري',
    'Smithsonian': 'سميثسونيان',
    'EBSCO': 'إبسكو',
    'Nature': 'مجلة نيتشر',
    'Archaeology': 'مجلة آركيولوجي',
    'egymonuments': 'موقع الوزارة',
    'AERA': 'مشروع الآثار',
    'KIU': 'جامعة كيوتو',
    'BBC': 'بي بي سي',
}
# Apparatus that is a code and never a subject: removed outright.
APPARATUS = ['PDF', 'OCR', 'UC', 'JE', 'CG', 'EA', 'KV', 'WHE', 'X',
             'Mouth', 'bulletins', 'ausführliches', 'Verzeichniss', 'Anabase',
             'Armageddon', 'Ibid', 'op', 'cit', 'No', 'Rec', 'Trav', 'ENiM',
             'Ka', 'Rev', 'Arch', 'ASAE', 'MDAIK', 'JEA']
# Codes that are apparatus wherever they stand: a listener gains nothing.
CODES = re.compile(r'\b(?:[A-Z]{1,3}\s?\.?\s?\d+[A-Za-z]?)\b|(?<![\u0621-\u064a])\b[TUPQ]\b')

ROMAN = {'III': 'الثالث', 'XIV': 'الرابع عشر', 'XXI': 'الحادي والعشرون', 'II': 'الثاني',
         'IV': 'الرابع', 'V': 'الخامس', 'VI': 'السادس', 'XVIII': 'الثامن عشر'}

# What the editor wrote about his own work: honesty for the reader, not narration.
# First person only. «لم يظهر عليها إلا خمسة ملوك» is the page's finding, not the
# editor talking about his own work, and an earlier version of this pattern deleted
# that whole sentence and left 084-smnds s4c with nothing to say.
# The verification words the page prints as a label above or inside a paragraph:
# «انتبه.», «موثّق:», «محل خلاف:», «لم يتحقق منه.». They tell a reader how sure the
# editor is; a listener hears a word with no referent and a warning about nothing.
# Owner's rule, 2026-12-17: these go. «حدود المعرفة» is NOT one of them -- it is a
# real section heading and it is spoken, so it must survive this rule.
_LABEL_WORD = r'(?:انتبه|موثّق|موثق|محل خلاف|لم يتحقق منه|لم يُتحقق منه)'
# A label followed by a colon is a label wherever it stands, and they stack
# («انتبه: محل خلاف: قراءة اسم المعبودة»).
APPARATUS_WORD_COLON = re.compile(r'(?:^|[\s،؛.؟!])' + _LABEL_WORD + r'\s*[:：]\s*')
# The same word standing at the start of a sentence and closed by a full stop.
APPARATUS_WORD_HEAD = re.compile(r'(?:^|(?<=[.؟!]\s))\s*' + _LABEL_WORD + r'\s*[.،]\s*')
# The badge as the page writes it: a span holding the word, then the sentence it
# labels, with no punctuation after it («موثّق ويصف سليم حسن…»). At the head of a
# sentence the word is the label; in the middle it is a word («وهو محل خلاف بينهم»).
APPARATUS_WORD_BADGE = re.compile(r'(?:^|(?<=[.؟!]\s))\s*' + _LABEL_WORD +
                                  r'\s+(?=[\u0621-\u064a])(?!و[\u0621-\u064a])')
# A source list read aloud: «المصدر: E. A. W. Budge, The Gods of the Egyptians…».
# The whole sentence is apparatus, not only its Latin letters.
SOURCE_LINE = re.compile(r'(?:^|(?<=[.؟!]\s))المصدر\s*:.*?'
                         r'(?=(?:[.؟!]\s*[\u0621-\u064a])|$)')
EDITOR = re.compile(r'[^.؟!]*(?:لم أقرأ|لم أفتح|لم نفتح|لم أحسم|لم نحسم|لم أصل|لم نصل|لم أتحقق|لم نتحقق|لم أجد في مصادري|لم نجد في مصادرنا|لم أستطع)[^.؟!]*[.؟!]')
# The page talking about its own widgets: «اضغط على أي رقم»، «اختر وجه اللوحة»،
# «الأرقام تقريبية الموضع»، «المعاينة المباشرة»، «هذا القسم مضاف». A listener is
# not clicking anything, and a sentence about the interface is not narration.
WIDGET = re.compile(r'[^.؟!]*(?:(?<![\u0621-\u064a])(?:اضغط|اختر)(?![\u0621-\u064a])|لترى ما تقوله|الأرقام تقريبية|المعاينة المباشرة|'
                    r'هذا القسم|هذه الصفحة|وكل شرح مأخوذ|الشرح مأخوذ)[^.؟!]*[.؟!]')
# Labels that are headings on the page and apparatus in the ear.
LABEL = re.compile(r'[^.؟!:]{0,45}(?:ما تقوله المصادر عن حدوده|خلاصة قراءة الصفحة|تنبيه|'
                   r'ما لا نعرفه|يستند إلى|المصدر|رأيه)\s*:\s*')
# The same labels standing at the start of a sentence, where the pattern above would
# have to eat the sentence before them. Strip the label, keep what it introduces.
LABEL_HEAD = re.compile(r'(^|[.،؛!؟:]\s*)(?:و?تنبيه(?:\s+(?:في\s+الاسم|ثانٍ|ثان|أول|آخر))?|ما تقوله المصادر عن حدوده|'
                        r'خلاصة قراءة الصفحة|قراءة الصفحة|ما لا نعرفه|'
                        r'استنتاج من المصادر(?:، وليس حقيقة مقررة)?|خلاصة المصادر)\s*:\s*')
# The verification badge, as a label with apparatus after it, and as a quoted name.
BADGE_LABEL = re.compile(r'لم\s*يُ?تحقق\s*منه\s*:\s*[^.؟!]*[.؟!]?')
BADGE_QUOTED = re.compile(r'«\s*لم\s*يُ?تحقق\s*منه\s*»')
UNVERIFIED = re.compile(r'\(\s*لم\s*يُ?تحقق\s*منه\s*\)')
HEADING = re.compile(r'[^.؟!]{0,40}(?:يستند إلى|ما تقوله المصادر|ما لا نعرفه|المصدر|رأيه)\s*:\s*')
# A bracketed reference is apparatus however it is written: a page number (ص24), a
# volume (ج1), a papyrus column and fragment (العمود 7، الشظية 79-80), an English
# citation. None of it is narration.
CITATION = re.compile(r'\((?:[^()]*(?:ص|ج|Ibid|No|op\.|cit\.|العمود|الشظية|الأسطر|السطر|اللوح)\s*[\d\u0660-\u0669][^()]*)\)')
# A scholarly citation written as names and years: «(دانهام 1978)», «(جاردنر وبيت 1952، جيفون
# 1974)». The CITATION rule above only sees a page, a volume or a catalogue code, so these
# survived into the narration and the listener heard a bibliography. A parenthetical that
# carries a four-digit year is a citation, unless it is a translation note -- the owner
# ruled on 2026-12-16 that a translation note is spoken, because it tells the listener the
# words are translated.
CITATION_YEAR = re.compile(r'\((?:[^()]|[\(][^()]*[\)])*?[\d\u0660-\u0669]{4}[^()]*\)')
TRANSLATION_NOTE = re.compile(r'بترجمة عن الإنجليزية|مترجمة عن الإنجليزية|العبارة مترجمة')
# A sentence that only points at another page: «وللتفصيل راجع صفحة منكاورع.» A listener
# cannot turn the page, so the pointer goes (owner's rule, 2026-12-15). The sentence is
# removed whole, not its words one by one.
# The phrasings a page uses to send the reader elsewhere. The owner widened this on 2026-12-16
# after «فنحيل القارئ إلى صفحة «نب إيراو الأول»» reached a script: the sentence is useful to a
# reader and useless to a listener, so the rule goes, not the page. «في هذه الصفحة» must survive --
# it talks about the page being read, it does not send anyone anywhere.
CROSS_PAGE = re.compile(r'(?:^|(?<=[.؟!])\s*)(?:و?للتفصيل\s+|و?للمزيد\s+)?'
                        r'(?:'
                        r'(?:راجع|انظر|اقرأ)\s+(?:أيضًا\s+|أيضا\s+)?صفحة'
                        r'|و?ف?نحيل\s+القارئ\s+إلى\s+صفحة'
                        r'|و?تجد\s+تفاصيله\s+في\s+صفحة'
                        r'|في\s+صفحة'
                        r')\s+[^.؟!]*[.؟!]?')
CODE = re.compile(r'\b(?:UC|KV|JE|CG|EA|KIU|CK|MDAIK|ASAE|JEA|GM|SAK|BIFAO|CdE|ZÄS)\s?\.?\s?\d+[A-Za-z]?\b')
YEAR = re.compile(r'\b(1[0-9]{3})\s?م\b')
# A date written the way the page writes it: 1849ق.م, 1887–1849ق.م, 1837-1819.
# The page also writes an alternate reading with a slash: «1152/51–1145/44ق.م».
# The audio says the range and drops the alternate, and the section goes on the
# review list, because dropping a reading is a decision a person should see.
DIG = r'[\d\u0660-\u0669]'
ALT = r'(?:\s*/\s*(' + DIG + r'{1,4}))?'
# A date on this site is written 1152/51–1145/44: a range, and inside it an
# alternate reading for each end. The reader wanted both kept, so the spoken form
# is «من 1152 إلى 1145 أو 44 قبل الميلاد» -- the slash becomes «أو», the dash
# becomes «إلى», and no number is spelled out in words.
BC_MARK = r'\s*(?:ق\.?\s?م\b|قبل\s+الميلاد)'
RANGE_BC = re.compile(r'(' + DIG + r'{3,4})' + ALT + r'\s*[–—-]\s*(' + DIG + r'{3,4})' + ALT + BC_MARK)
RANGE = re.compile(r'(' + DIG + r'{3,4})' + ALT + r'\s*[–—-]\s*(' + DIG + r'{3,4})' + ALT + r'(?![\d\u0660-\u0669])')
SLASH_PAIR = re.compile(r'(' + DIG + r'{3,4})\s*/\s*(' + DIG + r'{1,4})(?![\d\u0660-\u0669])')
BC_GLUED = re.compile(r'(' + DIG + r'{3,4})' + ALT + BC_MARK)
BARE_YEAR_PAREN = re.compile(r'\(\s*\d{3,4}\s*\)')
# A number pair is only a date when the sentence says so. The rule, set by the owner
# on 2026-12-16: expand a slash only when the pair is followed by «قبل الميلاد» or
# led by «في نحو» / «حوالي» / «نحو», and never after «ملف» / «ص» / «صفحة». Anything
# else is a file number, a page range or a catalogue number, and expanding it turned
# Rieholt's «ملف 17/6» into the year «1997 أو 6» and «ص395-396» into «صمن 395 إلى 396».
BC_MARK_RE = re.compile(BC_MARK)
DATE_LEAD = re.compile(r'(?:في\s+نحو|حوالي|نحو)\s*$')
APPARATUS_LEAD = re.compile(r'(?:ملف|صفحة|ص)\s*$')
# One number pair, or a dash range of two of them, as a single unit.
NUM_PAIR_UNIT = re.compile(r'\d{1,4}\s*/\s*\d{1,4}(?:\s*[–—-]\s*\d{1,4}\s*/\s*\d{1,4})?'
                           r'|\d{1,4}\s*[–—-]\s*\d{1,4}')


def protect_non_dates(t):
    """Hold back every number pair that the sentence does not present as a date.

    The date transforms below rewrite whatever they see, and they saw file numbers.
    A pair is kept as written unless «قبل الميلاد» follows it or «في نحو» /
    «حوالي» / «نحو» leads it, and never when «ملف» / «ص» / «صفحة» leads it.
    """
    kept, out, last = [], [], 0
    for m in NUM_PAIR_UNIT.finditer(t):
        before = t[max(0, m.start() - 24):m.start()]
        after = t[m.end():m.end() + 16]
        if APPARATUS_LEAD.search(before):
            keep = True          # a file number or a page range, whatever its shape
        elif '/' in m.group(0):
            # Only a slash carries an alternate reading, so only a slash can invent a
            # year. It is a date when «قبل الميلاد» follows or «في نحو» / «حوالي» /
            # «نحو» leads it.
            keep = not (bool(BC_MARK_RE.match(after)) or bool(DATE_LEAD.search(before)))
        else:
            # A plain dash range is a reading, not an expansion: «1920-1921» is read
            # «من 1920 إلى 1921» whatever the sentence is about.
            keep = False
        if not keep:
            continue
        kept.append(m.group(0))
        out.append(t[last:m.start()])
        out.append('\x00%d\x00' % (len(kept) - 1))
        last = m.end()
    out.append(t[last:])
    return ''.join(out), kept


def restore_non_dates(t, kept):
    if not kept:
        return t
    return re.sub(r'\x00(\d+)\x00', lambda m: kept[int(m.group(1))], t)

# Named repairs. Each one is a sentence the rules above broke in a way only a
# reader would notice, and each was reported by the reader before it was added.
REPAIRS = [
    (r'إن يعدّونه', 'إنهم يعدّونه'),        # 001-narmr s3: a quoted English subject was removed
    (r'على موقع\.', 'على موقعها.'),        # 001-narmr s3: the site's name was removed with it
    (r'\sوموقع\.', '.'),                  # 001-narmr s9
    (r'الأسرة صفر\.', ' '),                # 001-narmr s3: a heading glued into the text
    (r'«[^»]{0,60}»\s*:\s*[.،؛]', ' '),   # a label whose quoted English was removed: «…»:. 
    (r'\s*»\s*:\s*[.،؛]', ' '),
    (r':\s*[.،؛]', '.'),
    # The word PDF is apparatus and is removed, and it left its article standing:
    # «لا أرقام ملف الـ.» on 149-bsmatyk-althalth s7 and 146-awsrkwn-althalth s6.
    (r'ملف الـ\.', 'ملف البي دي إف.'),
    # «O’Connor» loses its O to the single-letter rule above, because the apostrophe
    # is not a letter: «’Connor» is what is left. The name is put back whole.
    (r"[\u2019']?Connor", 'أوكونور'),
    # «وU16175» loses the code letter and leaves «و 16175»: a catalogue number with a
    # conjunction in front of it, which is not a sentence.
    (r'(?:^|\s)و\s+\d{4,6}(?=[\s،.]|$)', ' '),
]
# The page's own furniture, said aloud. The audio narrates the content, not the
# interface: box titles, labels and hints belong on the screen only. On 2026-12-13
# the views section of 001-narmr read three of them in one breath -- the box title
# «ميزان الأدلة», «وما تقوله المصادر عن حدوده», and «ما كُتب تحت قراءة الصفحة» --
# and four sections opened with the label «قراءة الصفحة للمصادر (ليست حقيقة مقررة):».
# The user's rule: meaning that is real is said inside a full sentence, the rest goes.
# Each entry keeps what the sentence meant and drops the furniture that framed it.
FURNITURE = [
    (r'وفي نهاية أقسام[^.]{0,200}?ميزان الأدلة»?\s*:\s*[^.]*?حدوده\.?',
     'كل رأي هنا منسوب لصاحبه، ومعه ما يستند إليه، وحدود ما تقوله المصادر عنه.'),
    (r'الأحكام المنسوبة لأسماء[^.]{0,140}?قراءة الصفحة[^.]{0,140}?حقيقة مقررة\.?',
     'والأحكام المنسوبة لأسماء هي أقوالهم، ومقارنتي أنا بين المصادر ليست حقيقة مقررة.'),
    # The label this project added on 2026-12-13 is work-talk too: the sentence after
    # it is content, the label is the page talking about itself. The label goes
    # and the sentence stays.
    (r'قراءة الصفحة للمصادر\s*\(ليست حقيقة مقررة\)\s*:\s*', ''),
    # 2026-12-13, the owner's rule: a sentence about the page goes, a sentence about
    # the sources stays. The label «قراءة الصفحة» named the page, so the page now
    # says «استنتاج من المصادر» instead; the ear does not need either label.
    (r'استنتاج من المصادر(?:، وليس حقيقة مقررة)?\s*:\s*', ''),
    (r'(^|[.،؛!؟]\s*)خلاصة المصادر\s*:\s*', r'\1'),
    (r'(^|[.،؛!؟]\s*)قراءتي أنا للمصادر، لا حقيقة مقررة\s*:\s*', r'\1'),
    # 150-amyrtayws s9: a note about the printed edition's question mark. Its only
    # content is the page number it points at (ص١١٧), and page numbers are apparatus
    # the layer removes by rule, so the sentence arrives broken: «التي في للمؤلف».
    # The whole note goes.
    (r'وتنبيه\s+ثانٍ\s*:\s*علامة الشك[^.]*\.', ''),
]
# Section ids that are a list of sources, not narration: no audio for them at all.
NO_AUDIO = ('refs', 'sources', 'bibliography', 'references')
METRE = re.compile(r'(\d+)\s?م(?![^\s،.؛])')


def strip_latin_spans(t):
    """Quoted or bracketed spans that carry Latin letters are apparatus: drop them."""
    # A quoted span that holds a Latin word is usually a quoted English phrase and
    # goes whole. When it also holds Arabic, it is a quotation of a source with a
    # citation inside it, and deleting it took the Arabic with it: 150-amyrtayws s4
    # lost the dates 410 and 404 BCE and the recognition of Egypt's independence,
    # because the citation (Xenophon Anabase 1, 4, 5, 13) sat inside the quote. Those
    # are unwrapped instead, and the Latin inside is removed by the rules below.
    t = re.sub(r'«[^»]*[A-Za-zÀ-ÖØ-öø-ÿ][^»]*»',
               lambda m: (' ' + m.group(0)[1:-1].replace('«', '').replace('»', '') + ' '
                          if ARABIC.search(m.group(0)) else ' '), t)
    t = re.sub(r'\([^()]*[A-Za-zÀ-ÖØ-öø-ÿ][^()]*\)', ' ', t)
    t = re.sub(r'\[[^\[\]]*[A-Za-zÀ-ÖØ-öø-ÿ][^\[\]]*\]', ' ', t)
    return t


def spell_year(y):
    digits = ['صفر', 'واحد', 'اثنان', 'ثلاثة', 'أربعة', 'خمسة', 'ستة', 'سبعة', 'ثمانية', 'تسعة']
    names = {1: 'ألف', 2: 'ألفان', 3: 'ثلاثة آلاف', 4: 'أربعة آلاف', 5: 'خمسة آلاف'}
    n = int(y)
    thousands, rest = divmod(n, 1000)
    parts = []
    if thousands == 1:
        parts.append('ألف')
    elif thousands == 2:
        parts.append('ألفان')
    else:
        parts.append(names.get(thousands, '%d آلاف' % thousands))
    hundreds, rest = divmod(rest, 100)
    if hundreds:
        parts.append({1: 'مئة', 2: 'مئتان', 3: 'ثلاث مئة', 4: 'أربع مئة',
                      5: 'خمس مئة', 6: 'ست مئة', 7: 'سبع مئة', 8: 'ثمان مئة', 9: 'تسع مئة'}[hundreds])
    tens, units = divmod(rest, 10)
    if tens or units:
        tens_words = {1: 'عشرة', 2: 'عشرون', 3: 'ثلاثون', 4: 'أربعون', 5: 'خمسون',
                      6: 'ستون', 7: 'سبعون', 8: 'ثمانون', 9: 'تسعون'}
        if tens and units:
            parts.append('%s و%s' % (digits[units], tens_words[tens]))
        elif tens:
            parts.append(tens_words[tens])
        else:
            parts.append(digits[units])
    return 'سنة ' + ' و'.join(parts) + ' ميلاديًا'


def name_the_opinions(src, paragraphs):
    """Put the opinion's owner in front of it, from the data, not from a guess.

    A views paragraph on the page sits inside a card whose header carries the name.
    The data paragraph says «رأيه: يذكر أن المؤرخين اختلفوا» and the narration has
    already dropped the label, so reading it aloud gave a report with no reporter.
    build/add_holders.py writes the name onto the paragraph as `holder`; here the
    name goes in front of the sentence that carries that paragraph's own words.

    The insertion happens only where the paragraph's first five words begin a
    sentence. A paragraph whose words are found mid-sentence is left alone and
    reported, because a name in the wrong place is worse than a missing one.
    """
    skipped = []
    for q in paragraphs or []:
        holder = (q.get('holder') or '').strip()
        if not holder:
            continue
        body = OPINION_LABEL.sub('', (q.get('text') or '').strip())
        key = ' '.join(body.split()[:5])
        if not key:
            continue
        at = src.find(key)
        if at < 0:
            skipped.append((holder, key, 'not found'))
            continue
        head = src[:at]
        # A badge in brackets may stand between the stop and the sentence
        # («… تحسم الأمر. (لم يُتحقق منه) يقول إن …»); it is removed later, so it
        # does not make the sentence a continuation.
        if head.strip() and not re.search(r'[.؟!]\s*(?:\([^)]{0,40}\)\s*)*$', head):
            skipped.append((holder, key, 'mid-sentence'))
            continue
        src = head + holder + ' ' + src[at:]
    name_the_opinions.skipped = skipped
    return src


def spoken(text, labels=True):
    t = text or ''
    t = SOURCE_LINE.sub(' ', t)     # before any rule that eats the word «المصدر» and leaves the citation
    for pat, rep in FURNITURE:
        t = re.sub(pat, rep, t)
    t = re.sub(r'\[\s*\d+\s*\]', ' ', t)
    t = CITATION.sub(' ', t)
    t = CITATION_YEAR.sub(lambda m: ' ' if not TRANSLATION_NOTE.search(m.group(0)) else m.group(0), t)
    t = CROSS_PAGE.sub(' ', t)
    t = strip_latin_spans(t)
    t = BADGE_LABEL.sub(' ', t)
    t = BADGE_QUOTED.sub(' ', t)
    t = LABEL_HEAD.sub(r'\1', t)          # keep the full stop that ends the sentence before the label
    t = LABEL.sub(' ', t)
    t = HEADING.sub(' ', t)
    if labels:
        for _ in range(4):        # labels stack, and one pass leaves the second
            t = APPARATUS_WORD_COLON.sub(' ', t)
            t = APPARATUS_WORD_HEAD.sub(' ', t)
            t = APPARATUS_WORD_BADGE.sub(' ', t)
    t = EDITOR.sub(' ', t)
    t = WIDGET.sub(' ', t)
    t = UNVERIFIED.sub(' ', t)
    t = CODES.sub(' ', t)
    t = CODE.sub(' ', t)
    for pat, ar in ENGLISH:
        t = re.sub(pat, ar, t, flags=re.I)
    for code in APPARATUS:
        t = re.sub(r'(?<![A-Za-zÀ-ÿ])' + re.escape(code) + r'(?![A-Za-zÀ-ÿ])', ' ', t)
    # The same name with a straight apostrophe is the same name.
    t = re.sub(r"(?<![A-Za-z])O'Connor(?![A-Za-z])", 'أوكونور', t)
    t = re.sub(r"(?<![A-Za-z])O\u2019Connor(?![A-Za-z])", 'أوكونور', t)
    # A slash or a bare apostrophe left where a code was removed.
    t = re.sub(r'\s*/\s*(?=[\s،.]|$)', ' ', t)
    t = re.sub(r'(?<![\u0621-\u064a\w])[\u2019\'](?![\u0621-\u064a\w])', ' ', t)
    for latin, ar in sorted(SITE_AR.items(), key=lambda kv: len(kv[0]), reverse=True):
        t = re.sub(r'(?<![A-Za-zÀ-ÿ])' + re.escape(latin) + r'(?![A-Za-zÀ-ÿ])', ar, t)
    for latin, ar in sorted(MAP.items(), key=lambda kv: len(kv[0]), reverse=True):
        t = re.sub(r'(?<![A-Za-zÀ-ÿ])' + re.escape(latin) + r'(?![A-Za-zÀ-ÿ])', ar, t)
    # Single letters last: «O’Connor» and «UCL» must be replaced whole first, or the
    # letter rule eats their first letter and leaves «و أوكونور» behind.
    t = re.sub(r'(?<![A-Za-zÀ-ÿ])[A-Za-z](?![A-Za-zÀ-ÿ])', ' ', t)
    for r, ar in ROMAN.items():
        t = re.sub(r'(?<![A-Za-z])' + r + r'(?![A-Za-z])', ar, t)
    t, _kept_pairs = protect_non_dates(t)

    def _full(num, alt):
        """The alternate reading written out in full: «1134/32» is 1134 or 1132.

        The source abbreviates the alternate to its last digits, and spoken as
        «1134 أو 32» the second number is not a year. The century comes back from
        the first number. It only holds while the two share their hundreds, which
        is what the abbreviation means: when the source writes «1103/1099» the
        alternate is already whole and is left alone.
        """
        if not alt:
            return num
        if len(alt) >= len(num):
            return alt
        return num[:-len(alt)] + alt

    def _end(num, alt):
        return '%s أو %s' % (num, _full(num, alt)) if alt else num
    t = RANGE_BC.sub(lambda m: 'من %s إلى %s قبل الميلاد'
                     % (_end(m.group(1), m.group(2)), _end(m.group(3), m.group(4))), t)
    t = BC_GLUED.sub(lambda m: '%s قبل الميلاد' % _end(m.group(1), m.group(2)), t)
    t = re.sub(r'قبل\s+الميلاد\s+قبل\s+الميلاد', 'قبل الميلاد', t)
    t = RANGE.sub(lambda m: 'من %s إلى %s'
                  % (_end(m.group(1), m.group(2)), _end(m.group(3), m.group(4))), t)
    t = SLASH_PAIR.sub(lambda m: '%s أو %s' % (m.group(1), _full(m.group(1), m.group(2))), t)
    t = restore_non_dates(t, _kept_pairs)
    t = BARE_YEAR_PAREN.sub(' ', t)
    t = YEAR.sub(lambda m: '%s ميلاديًا' % m.group(1), t)
    t = METRE.sub(r'\1 مترًا', t)
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s+([.،؛:!؟])', r'\1', t)
    t = re.sub(r'([.،؛:])\s*\1+', r'\1', t)
    t = re.sub(r'،\s*([.؟!])', r'\1', t)          # «سليم حسن،.» -> «سليم حسن.»
    t = re.sub(r'([.؟!])\s*،', r'\1', t)
    for pat, rep in REPAIRS:
        t = re.sub(pat, rep, t)
    t = re.sub(r'\s+([.،؛:!؟])', r'\1', t)
    t = re.sub(r'^[\s.،؛:!؟»-]+', '', t)
    t = re.sub(r'[\s،؛:]+$', '', t).strip()
    return t


# ---------------------------------------------------------------- beliefs pages
# The beliefs pages are static HTML with the sections in <details> and the audio
# index in a `var S` object. Their apparatus is markup, not prose: a verification
# badge is a <span class="bdg">, the warning is an <h3>انتبه</h3>, and a source list
# is a whole section. A heading is content even when its words look like a label:
# «حدود المعرفة» and «ما لم يتحقق منه» are section titles and they are spoken.
WARN_HEAD = {'انتبه'}


class _Sections(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sec = None; self.out = {}; self.mode = None; self.buf = []
        self.skip = 0; self.sum = False; self.in_title = False; self.tbuf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs); cls = a.get('class') or ''
        if tag == 'details' and a.get('id'):
            self.sec = a['id']; self.out.setdefault(self.sec, [])
        elif self.sec is None:
            return
        elif tag == 'summary':
            self.sum = True
        elif tag == 'span' and self.sum and 't' in cls.split():
            self.in_title = True; self.tbuf = []
        elif tag in ('h3', 'h4'):
            self.mode = 'h'; self.buf = []
        elif tag == 'p':
            self.mode = 'p'; self.buf = []
        elif tag == 'span' and 'bdg' in cls:
            self.skip += 1
        elif tag == 'sup':
            self.skip += 1

    def handle_endtag(self, tag):
        if tag == 'summary':
            self.sum = False
        elif tag == 'span' and self.in_title:
            t = re.sub(r'\s+', ' ', ''.join(self.tbuf)).strip()
            if t:
                self.out[self.sec].append(('h', t))
            self.in_title = False; self.tbuf = []
        elif tag in ('h3', 'h4', 'p') and self.mode:
            t = re.sub(r'\s+', ' ', ''.join(self.buf)).strip()
            if t:
                self.out[self.sec].append((self.mode, t))
            self.mode = None; self.buf = []
        elif tag in ('span', 'sup') and self.skip:
            self.skip -= 1

    def handle_data(self, d):
        if self.in_title:
            self.tbuf.append(d)
        elif not self.skip and self.mode:
            self.buf.append(d)


def _var_s(html):
    i = html.find('var S=')
    if i < 0:
        return {}
    j = html.find('{', i); depth = 0; k = j
    while k < len(html):
        c = html[k]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                break
        elif c == '"':
            k += 1
            while k < len(html) and html[k] != '"':
                if html[k] == '\\':
                    k += 1
                k += 1
        k += 1
    try:
        return json.loads(html[j:k + 1])
    except Exception:
        return {}


def beliefs_text(items):
    """The section's text in the order the page reads it, apparatus out.

    A heading belongs where the page puts it. Hoisting every heading to the front
    glued «الصفات» and «الأصل» into one phrase and read a sub-heading before the
    section's opening sentence.
    """
    parts = []
    for kind, t in items:
        if kind == 'h':
            if t.strip(' .:') in WARN_HEAD:
                continue
            # A heading keeps its own words: «محل خلاف وحدود المعرفة» is a title, and
            # stripping its first word left a dangling «وحدود المعرفة».
            parts.append(spoken(t.strip().rstrip('.') + '.', labels=False))
        else:
            parts.append(spoken(t))
    return ' '.join(x for x in parts if x and x.strip())


def build(check_only=False):
    report, written = [], 0
    if not check_only:
        os.makedirs(OUT, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(ROOT, 'data/kings/*.json'))):
        if p.endswith(('index.json', 'old-kingdom.json')) or '.images.' in p:
            continue
        slug = os.path.basename(p)[:-5]
        d = json.load(open(p, encoding='utf-8'))
        sections = []
        for s in d.get('sections') or []:
            if (s.get('id') or '').lower() in NO_AUDIO:
                continue          # a source list is not narration and gets no audio
            src = s.get('narration') or ' '.join(x.get('text') or '' for x in (s.get('paragraphs') or []))
            src = name_the_opinions(src, s.get('paragraphs'))
            sp = re.sub(r'\s{2,}', ' ', spoken(src)).strip()
            if not sp:
                if (src or '').strip():
                    report.append({'file': slug, 'section': s.get('id'), 'latin_left': '',
                                   'removed_chars': len(src), 'review': 'empty',
                                   'spoken': ''})
                continue
            latin = LATIN.findall(sp)
            sections.append({'id': s.get('id'), 'heading': s.get('heading') or s.get('title') or '', 'spoken': sp})
            # A section worth a human's eye: something was removed from it, or what is
            # left does not read like a sentence.
            src_len = len(src)
            # A section is worth a reader's eye when what is left does not read as a
            # sentence: a dangling comma before a full stop, a space before a full
            # stop, a dash between two numbers, «1849ق.م» with no space, a last word
            # that is a function word, or no closing punctuation at all. Losing
            # apparatus is expected and is not a defect.
            # Per section: the source of THIS section carried an alternate reading and
            # the spoken string does not, so a reading was dropped here.
            # Both readings are kept now («1152 أو 51»), so a slash in the source is no
            # longer a reason to review. Only a reading that vanished without a trace is.
            slash_dropped = bool(re.search(r'\d\s*/\s*\d', src or '')) and ' أو ' not in sp
            suspicious = slash_dropped or bool(re.search(r'،\s*[.؟!]|\s+[.،]|\d\s*[–—-]\s*\d|\dق|'
                                        r'(?:^|\s)(?:و|من|في|على|عن|إلى|لا|وموقع)\.?\s*$', sp))
            if latin or suspicious:
                report.append({'file': slug, 'section': s.get('id'),
                               'latin_left': ''.join(sorted(set(latin))),
                               'removed_chars': src_len - len(sp),
                               'review': 'yes' if suspicious else '',
                               'spoken': sp[:200]})
        if not check_only:
            json.dump({'slug': slug, 'sections': sections},
                      open(os.path.join(OUT, slug + '.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
            written += 1
    # ---- beliefs: the same layer, from the pages' own HTML
    bout = os.path.join(ROOT, 'data/narration/spoken-beliefs')
    if not check_only:
        os.makedirs(bout, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(ROOT, 'beliefs/*/index.html'))):
        slug = p.split(os.sep)[-2]
        html = open(p, encoding='utf-8').read()
        idx = _var_s(html)
        if not idx:
            continue
        par = _Sections(); par.feed(html)
        sections = []
        for sid in idx:
            items = par.out.get(sid) or []
            src = beliefs_text(items)
            if not src.strip():
                report.append({'file': slug, 'section': sid, 'latin_left': '',
                               'removed_chars': 0, 'review': 'empty', 'spoken': ''})
                continue
            sp = re.sub(r'\s{2,}', ' ', src).strip()
            latin = LATIN.findall(sp)
            sections.append({'id': sid, 'spoken': sp})
            if latin:
                report.append({'file': slug, 'section': sid,
                               'latin_left': ''.join(sorted(set(latin))),
                               'removed_chars': len(src) - len(sp),
                               'review': '', 'spoken': sp[:200]})
        if not check_only:
            json.dump({'slug': slug, 'sections': sections},
                      open(os.path.join(bout, slug + '.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
            written += 1
    return written, report


def main(argv):
    check_only = '--check' in argv
    written, report = build(check_only)
    if '--report' in argv:
        import csv
        path = argv[argv.index('--report') + 1]
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=['file', 'section', 'latin_left', 'removed_chars', 'review', 'spoken'])
            w.writeheader()
            w.writerows(report)
    latin_n = sum(1 for r in report if r['latin_left'])
    review_n = sum(1 for r in report if r.get('review'))
    print('%d spoken files %s | %d sections still carrying a Latin letter | %d sections to review'
          % (written, 'checked' if check_only else 'written', latin_n, review_n))
    for r in report[:12]:
        print('   %-24s %-6s %-10s %s' % (r['file'], r['section'], r['latin_left'], r['spoken'][:90]))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
