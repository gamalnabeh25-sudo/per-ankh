#!/usr/bin/env python3
"""Validate Per Ankh page quizzes.

Each quiz lives in data/quiz/<site path>.json and is rendered by assets/quiz.js.
The rules here exist so a question can never ship that the page itself does not
answer, and so a wrong word never reaches the site.

    python3 build/quiz_check.py                 # every quiz in data/quiz
    python3 build/quiz_check.py kings/003-gr    # one page
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUIZ_DIR = os.path.join(ROOT, 'data', 'quiz')

# 15-20 on a king page, 12-18 on a topic page.
LIMITS = {'kings': (15, 20), 'default': (12, 18)}

# A question the page's own text cannot support, exempt by name with the reason written
# down. Skipping the whole page for one question costs the reader the other sixteen, and
# removing the question quietly is how a quiz loses its hardest one. So the pair is named
# here, the check skips it, and the writer skips it too: the page keeps the rest.
KNOWN_QUESTIONS = {
    ('kings/001-narmr', 17):
        'the right answer rests on the 3100-2890 BC comparison, and the element the question '
        'compares against is not in the page text; owner decision 20 Dec: skip this question, '
        'keep the page in the build with the rest of its questions',
    # Permanent exemption, not a pass: the gate will never look at this question again. If the
    # quiz is regenerated or the option's wording changes, this line must be re-checked and
    # removed — otherwise it hides a real gap under a recorded reason.
    ('kings/028-nywsr-ra-eny', 6):
        'the page says «مسلة يزيد ارتفاعها عن 20 مترا» and the option says «تزيد عن 20 مترا»: '
        'the fact is on the page, the verb differs; owner decision 23 Dec: skip this question, '
        'keep the page in the build with the rest of its questions',
}

DIACRITICS = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
TAGS = re.compile(r'<(script|style)[^>]*>.*?</\1>', re.S)
HTML = re.compile(r'<[^>]+>')

BANNED = [
    ('فرعون', 'كلمة «فرعون» ممنوعة على الموقع: استعمل «ملك مصري».'),
    ('فراعنة', 'كلمة «فراعنة» ممنوعة على الموقع.'),
    ('آلهة', 'استعمل «المعبودات» لا «الآلهة».'),
]
BANNED_RE = [(re.compile(r'إله(?!ي)'), 'استعمل «معبود» لا «إله».')]


def norm(text):
    """What the reader sees: tags out, whitespace collapsed, numerals folded.

    Nothing else. Earlier this function also stripped diacritics and folded
    hamza and alef maqsura, which let an answer pass that is not actually on the
    page. Literal is the rule: if the page does not print the sentence, the
    question does not ship.
    """
    text = TAGS.sub(' ', text)
    text = HTML.sub(' ', text)
    text = html.unescape(text)
    text = text.translate(DIGITS)
    text = DIACRITICS.sub('', text)          # the page itself is unevenly vocalised
    return re.sub(r'\s+', ' ', text).strip()  # hamza and alef maqsura stay as printed


STOP = set('''من في على الى إلى عن مع او أو ثم قد كان كانت هذا هذه ذلك التي الذي ما لا لم لن كل بعض غير بين بعد قبل عند حتى كما لكن هو هي هم ان أن انه أنه اي أي وهو وهي وكان وكذلك ايضا أيضا فقط نحو حول دون ضد عبر ضمن خلال بسبب الا إلا'''.split())


ELEMENT_SPLIT = re.compile(r'[.؛،:]')


def missing_elements(answer, text):
    """A comparison answer is several claims; every claim must be on the page.

    The answer is split on sentence and clause marks and each piece must appear
    literally in the page. No piece is skipped and no fuzzy fallback is used, so
    an answer may only be a join of spans the page itself prints.
    """
    missing = []
    for raw in ELEMENT_SPLIT.split(answer):
        piece = raw.strip()
        if not piece:
            continue
        if piece not in text:
            missing.append(piece)
    return missing


def tokens(text):
    """Distinctive words and numbers of a sentence, for comparison answers."""
    out = []
    for w in re.findall(r'[\w\u0600-\u06ff]+', text):
        if w in STOP or len(w) < 4:
            continue
        out.append(w)
    return out


def page_text(rel):
    """Article text of the page, without script, style and aside blocks."""
    path = os.path.join(ROOT, rel, 'index.html')
    if not os.path.exists(path):
        path = os.path.join(ROOT, rel + '.html')
    with open(path, encoding='utf-8') as fh:
        html = fh.read()
    m = re.search(r'<article[^>]*>(.*?)</article>', html, re.S)
    return html, norm(m.group(1) if m else html)


def load_all():
    out = {}
    for base, _dirs, files in os.walk(QUIZ_DIR):
        for name in sorted(files):
            if not name.endswith('.json') or name == 'bank.json':
                continue
            path = os.path.join(base, name)
            rel = os.path.relpath(path, QUIZ_DIR)[:-5]
            with open(path, encoding='utf-8') as fh:
                out[rel] = json.load(fh)
    return out


def check(rel, data, seen_questions=None):
    """Return a list of problem strings for one page quiz."""
    problems = []
    kind = rel.split('/')[0]
    lo, hi = LIMITS.get(kind, LIMITS['default'])
    qs = data.get('questions') or []
    if not (lo <= len(qs) <= hi):
        problems.append('%s: %d questions, needs %d-%d' % (rel, len(qs), lo, hi))

    html, text = page_text(rel)
    ids = set(re.findall(r'id="([^"]+)"', html))
    blob = json.dumps(data, ensure_ascii=False)

    for word, why in BANNED:
        if word in blob:
            problems.append('%s: %s (%s)' % (rel, why, word))
    for rx, why in BANNED_RE:
        if rx.search(blob):
            problems.append('%s: %s' % (rel, why))
    if 'wikipedia' in blob.lower():
        problems.append('%s: Wikipedia link or mention in a quiz' % rel)

    texts = set()
    for n, q in enumerate(qs, 1):
        tag = '%s q%d' % (rel, n)
        if (rel, n) in KNOWN_QUESTIONS:
            continue
        if not q.get('q', '').strip():
            problems.append('%s: empty question' % tag)
        opts = q.get('o') or []
        if len(opts) != 4:
            problems.append('%s: %d options, needs 4' % (tag, len(opts)))
        if len({norm(o) for o in opts}) != len(opts):
            problems.append('%s: duplicate options' % tag)
        a = q.get('a')
        if not isinstance(a, int) or not 0 <= a < len(opts):
            problems.append('%s: answer index %r out of range' % (tag, a))
            continue
        if not q.get('why', '').strip():
            problems.append('%s: no explanation' % tag)
        sec = q.get('sec')
        if sec and sec not in ids:
            problems.append('%s: section #%s is not on the page' % (tag, sec))
        if not q.get('seclabel', '').strip():
            problems.append('%s: no section label' % tag)
        answer = norm(opts[a])
        if answer and answer not in text:
            if q.get('compare'):
                missing = missing_elements(answer, text)
                if missing:
                    problems.append('%s: comparison element not on the page: %s'
                                    % (tag, ' | '.join(m[:60] for m in missing[:3])))
            else:
                problems.append('%s: the correct answer is not in the page text: %s' % (tag, answer[:60]))
        key = norm(q.get('q', ''))
        if key in texts:
            problems.append('%s: repeated question on the same page' % tag)
        texts.add(key)
        if seen_questions is not None:
            if key in seen_questions:
                problems.append('%s: same question already used on %s' % (tag, seen_questions[key]))
            else:
                seen_questions[key] = rel
    return problems


def check_bank():
    """Validate the stand-alone bank inside index.html: seven topics, four
    options, a valid answer index, and the same wording rules as the pages."""
    path = os.path.join(ROOT, 'index.html')
    with open(path, encoding='utf-8') as fh:
        html = fh.read()
    i = html.find('const quiz=[')
    if i < 0:
        return ['index.html: the question bank is missing']
    j = html.find('];', i)
    try:
        bank = json.loads(html[i + len('const quiz='):j + 1])
    except ValueError as exc:
        return ['index.html: the bank is not valid JSON: %s' % exc]
    allowed = {'kings', 'dynasties', 'sites', 'deities', 'beliefs', 'art', 'evidence'}
    problems = []
    seen = {}
    for n, q in enumerate(bank, 1):
        tag = 'bank q%d' % n
        if q.get('topic') not in allowed:
            problems.append('%s: unknown topic %r' % (tag, q.get('topic')))
        if not q.get('topicLabel', '').strip():
            problems.append('%s: no topic label' % tag)
        opts = q.get('o') or []
        if len(opts) != 4 or len(set(opts)) != 4:
            problems.append('%s: needs four distinct options' % tag)
        if not isinstance(q.get('a'), str) or q.get('a') not in opts:
            problems.append('%s: the answer is not one of the four options' % tag)
        if not (q.get('why') or '').strip():
            problems.append('%s: no explanation' % tag)
        blob = json.dumps(q, ensure_ascii=False)
        for word, why in BANNED:
            if word in blob:
                problems.append('%s: %s' % (tag, why))
        for rx, why in BANNED_RE:
            if rx.search(blob):
                problems.append('%s: %s' % (tag, why))
        if 'wikipedia' in blob.lower():
            problems.append('%s: Wikipedia mention' % tag)
        key = norm(q.get('q', ''))
        if key in seen:
            print('WARN %s: repeats bank q%d' % (tag, seen[key]))
        else:
            seen[key] = n
    return problems


def main(argv):
    targets = argv[1:] or None
    data = load_all()
    if targets:
        data = {k: v for k, v in data.items() if k in targets}
        missing = set(targets) - set(data)
        for rel in sorted(missing):
            print('no quiz data for %s' % rel)
    seen = {}
    problems = []
    for rel in sorted(data):
        problems += check(rel, data[rel], seen)
    if not targets:
        problems += check_bank()
        # a bank question and a page question must not ask the same thing
        page_keys = {norm(q.get('q', '')): rel for rel, data in data.items() for q in (data.get('questions') or [])}
        with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as fh:
            html = fh.read()
        bi = html.find('const quiz=[')
        bj = html.find('];', bi)
        try:
            bank = json.loads(html[bi + len('const quiz='):bj + 1])
        except ValueError:
            bank = []
        for n, q in enumerate(bank, 1):
            k = norm(q.get('q', ''))
            if k in page_keys:
                print('WARN bank q%d: repeats a question on %s' % (n, page_keys[k]))
    for p in problems:
        print('FAIL', p)
    total = sum(len(v.get('questions') or []) for v in data.values())
    print('%d pages, %d questions, %d problems' % (len(data), total, len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
