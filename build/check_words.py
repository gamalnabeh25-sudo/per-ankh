#!/usr/bin/env python3
"""Guard for the two words the owner banned site-wide.

His words, recorded in memory (`knowledge/preferences/per-ankh-content.md`):
  - Nov 27 16:28: «بلاش كلمة فرعون في الموقع كله… ملك مصري بس»
    «مش عايز حكم فرعوني ولا كلمة فرعون ولا فراعنة»
  - Nov 26 15:06: «مفيش حاجه اسمها الاله»
Derived forms he kept: إلهي، الإلهية، الألوهية.

So our own page text may not call the king فرعون in any form, and may not say
إله / الإله / آلهة outside a quotation from a source. A source's own title is
allowed in both cases, because a title is not our wording: the article
«الآلهة الكونية وفكرة الخلق…» and the book «مصر الفرعونية» stay as they are.

Exits non-zero when a page or a content draft breaks either rule, so a batch can
be gated before it is built:

    python3 build/check_words.py                  # the whole repo
    python3 build/check_words.py PATH [PATH...]   # files, directories or drafts
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'assets', 'audio', 'node_modules', '.git', 'supabase'}

# فرعون and every form of it, including فراعنة and the adjective فرعوني/فرعونية
FIROUN = re.compile(r'(?:ال)?فر(?:عون|اعن)[\u0621-\u0652]*')
# bare إله / الإله / آلهة / الآلهة and every form built on them - إلهة، الإلهة،
# إلههم، آلهتهم - but not the derived forms the owner kept: إلهي، إلهية، الإلهية،
# الألوهية. The word is matched at word level: an optional suffix from the
# pronoun and feminine set below, then a letter lookahead, so a form ending in
# ة or هم is caught. The previous pattern required the word to end right after
# إله, and since ة and ه are letters it never matched إلهة - a false negative on
# exactly the form the rule is about.
# Arabic letters only: diacritics (U+064B-U+0652) and the kashida U+0640 are
# not letters, so a tanween ending - إلهًا، إلهٌ، إلهٍ - is still the word.
LETTER = '\u0621-\u063a\u0641-\u064a'
ILAH = re.compile(
    r'(?<![%s])(?:ال)?(?:آلهة|إله|آله)'
    r'(?:ة|ت)?(?:هم|هما|هن|ها|ه|نا|كم|كن|ك)?'
    r'(?![%s])' % (LETTER, LETTER))

# a title is introduced by one of these words just before its opening «
TITLE_CUES = ('كتاب', 'مقال', 'مجلة', 'موسوعة', 'عنوان', 'بعنوان', 'دراسة',
              'رسالة', 'دورية', 'صحيفة', 'جريدة', 'ديوان')

# place names that carry the word and are not our description of a king:
# مصطبة فرعون at Saqqara, جزيرة فرعون in the Gulf of Aqaba, and the like
PLACE_NAMES = ('مصطبة فرعون', 'مصطبه فرعون', 'جزيرة فرعون', 'جبل فرعون', 'وادي فرعون')


def plain_text(raw):
    """HTML (or plain text) to text, with a per-character flag: inside «…» or not."""
    raw = re.sub(r'<(script|style)\b.*?</\1>', ' ', raw, flags=re.S | re.I)
    text = re.sub(r'<[^>]+>', ' ', raw)
    inside, flags = False, []
    for ch in text:
        if ch == '«':
            inside = True
            flags.append(True)
            continue
        if ch == '»':
            flags.append(True)
            inside = False
            continue
        flags.append(inside)
    return text, flags


def in_source_title(text, start, flags):
    """True when the hit is a source's own title rather than our wording."""
    if not flags[start]:
        return False
    opener = text.rfind('«', 0, start)
    lead = text[max(0, opener - 40):opener]
    return any(cue in lead for cue in TITLE_CUES)


def in_place_name(text, start, end):
    """True when the hit is part of a real place name rather than a description."""
    window = text[max(0, start - 24):end + 24]
    return any(name in window for name in PLACE_NAMES)


def check_text(text, flags, label, problems):
    for m in FIROUN.finditer(text):
        if in_source_title(text, m.start(), flags) or in_place_name(text, m.start(), m.end()):
            continue
        problems.append((label, 'فرعون', text[max(0, m.start() - 70):m.start() + 70]))
    for m in ILAH.finditer(text):
        if flags[m.start()]:
            continue
        problems.append((label, 'إله/آلهة', text[max(0, m.start() - 70):m.start() + 70]))


def walk_strings(node, key=''):
    if isinstance(node, str):
        yield key, node
    elif isinstance(node, dict):
        for k, v in node.items():
            for item in walk_strings(v, str(k)):
                yield item
    elif isinstance(node, list):
        for i, v in enumerate(node):
            for item in walk_strings(v, '%s[%d]' % (key, i)):
                yield item


def check_file(path):
    problems = []
    raw = open(path, encoding='utf-8', errors='ignore').read()
    if path.endswith('.json'):
        try:
            data = json.loads(raw)
        except ValueError:
            return problems
        for key, value in walk_strings(data):
            text, flags = plain_text(value)
            check_text(text, flags, '%s:%s' % (path, key), problems)
        return problems
    text, flags = plain_text(raw)
    check_text(text, flags, path, problems)
    return problems


def targets(args):
    if args:
        for a in args:
            if os.path.isdir(a):
                for ext in ('html', 'json'):
                    for p in glob.glob(os.path.join(a, '**', '*.' + ext), recursive=True):
                        if not SKIP_DIRS & set(p.split(os.sep)):
                            yield p
            else:
                yield a
        return
    for ext in ('html', 'json'):
        for p in glob.glob(os.path.join(ROOT, '**', '*.' + ext), recursive=True):
            if not SKIP_DIRS & set(os.path.relpath(p, ROOT).split(os.sep)):
                yield p


def run(argv=None):
    """Return (exit code, report lines) so check_pages.py can fold it in."""
    argv = list(argv or [])
    lines, bad, scanned = [], 0, 0
    for path in sorted(targets(argv)):
        scanned += 1
        for label, word, ctx in check_file(path):
            bad += 1
            lines.append('FAIL %-46s %-9s %s' % (
                os.path.relpath(label.split(':')[0], ROOT)[:46], word, ' '.join(ctx.split())))
    lines.append('banned-word guard: %d files scanned, %d hits' % (scanned, bad))
    return (1 if bad else 0), lines


def main(argv):
    code, lines = run(argv)
    print('\n'.join(lines))
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
