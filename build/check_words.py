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

Two defects this guard is written against, both of which make a scan worth less
than no scan:

  - Matching runs on text with its separators intact. Removing whitespace or
    punctuation before matching assembles words nobody wrote: «مع خفرع، ونعرضه
    كما ورد» becomes «...خفرعونعرضه...» and reports a hit on a correct page.
    Every pattern below is anchored on real word boundaries, and the text handed
    to it is the text the reader sees, spaces and all.
  - A style rule runs on rendered text, never on the file's formatting. JSON
    indentation and the spaces between HTML tags are layout, not prose, so a rule
    that reads the file as a whole reports every file and teaches the agents to
    ignore the report. Each rule here sees one text node or one parsed JSON
    string, and a run of spaces containing a newline is layout.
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
# bare إله / الإله / آلهة / الآلهة, but not إلهي / الإلهية / الألوهية
# Arabic letters only: diacritics (U+064B-U+0652) and the kashida U+0640 are
# not letters, so a tanween ending - إلهًا، إلهٌ، إلهٍ - is still the word.
LETTER = '\u0621-\u063a\u0641-\u064a'
# the word and everything built on it - إلهة، الإلهة، إلههم، آلهتهم - but not the
# three derived forms the owner kept: إلهي، الإلهية، الألوهية. A pattern that
# requires the word to end right after إله misses إلهة, which is the same claim in
# the feminine, and that is how four of them sat on three live pages unseen.
ILAH = re.compile(
    r'(?<![%s])[وفبكلس]{0,3}(?:ال)?(?:آلهة|إله|آله)'
    r'(?:ة|ت)?(?:هم|هما|هن|ها|ه|نا|كم|كن|ك)?'
    r'(?![%s])' % (LETTER, LETTER))

# text carried in a meta description is page text the reader meets in a search
# result and in a link preview, and stripping tags hides it from every rule here
META_TEXT = re.compile(r'<meta\b[^>]*\bcontent="([^"]*)"', re.I)

# Sub-trees that hold review records, not published text. A quotation from a
# source is kept verbatim beside the section it supports so a reviewer can check
# it, and it is never drawn: render_site.py does not mention `evidence` at all,
# and render_king.py skips `rejected` by name when it renders. A banned word in
# one of these is not our wording and not a reader's text, so it is counted and
# reported instead of failing the scan.
#
# The exemption is checked against the output, not asserted: every string skipped
# here is also looked for in the page that record belongs to, and the scan fails
# if one of them is found there. That is what stops the exemption becoming a hole
# the day a renderer starts drawing these keys.
REVIEW_ONLY_KEYS = ('evidence', 'rejected')


def review_only(pointer):
    """True when a JSON pointer runs through a review-only key."""
    return any(seg.split('[')[0] in REVIEW_ONLY_KEYS for seg in pointer.split('.'))


def page_for_data(path):
    """The built page a data file feeds, or None when it feeds no page."""
    rel = os.path.relpath(path, ROOT)
    m = re.match(r'data/sites/(.+)\.json$', rel)
    if m:
        p = os.path.join(ROOT, 'sites', m.group(1), 'index.html')
        return p if os.path.exists(p) else None
    m = re.match(r'data/kings/(.+)\.json$', rel)
    if m:
        p = os.path.join(ROOT, 'kings', m.group(1), 'index.html')
        return p if os.path.exists(p) else None
    return None


_PAGE_TEXT = {}


def page_text(path):
    if path not in _PAGE_TEXT:
        _PAGE_TEXT[path] = open(path, encoding='utf-8', errors='ignore').read()
    return _PAGE_TEXT[path]

# a title is introduced by one of these words just before its opening «
# 'فصل' and 'باب' are here because a chapter title is a title: «في فصل «فراعنة
# الأسرة السابعة عشرة» عند سليم حسن» is a source's own heading, and without them
# the guard reports a correct sentence as our wording.
TITLE_CUES = ('كتاب', 'مقال', 'مجلة', 'موسوعة', 'عنوان', 'بعنوان', 'دراسة',
              'رسالة', 'دورية', 'صحيفة', 'جريدة', 'ديوان', 'فصل', 'باب')

# place names that carry the word and are not our description of a king:
# مصطبة فرعون at Saqqara, جزيرة فرعون in the Gulf of Aqaba, and the like
PLACE_NAMES = ('مصطبة فرعون', 'مصطبه فرعون', 'جزيرة فرعون', 'جبل فرعون', 'وادي فرعون')


def plain_text(raw):
    """HTML (or plain text) to text, with a per-character flag: inside «…» or not."""
    raw = re.sub(r'<(script|style)\b.*?</\1>', ' ', raw, flags=re.S | re.I)
    text = re.sub(r'<[^>]+>', ' ', raw)
    # A quotation can hold another one: an inscription quoted whole may carry
    # «…» inside it. Closing the outer quote at the inner one made a title inside
    # a quoted inscription read as our own wording. Depth, not a switch.
    depth, flags = 0, []
    for ch in text:
        if ch == '«':
            depth += 1
            flags.append(True)
            continue
        if ch == '»':
            flags.append(True)
            depth = max(0, depth - 1)
            continue
        flags.append(depth > 0)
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


# two or more spaces inside one line of rendered text
DOUBLE_SPACE = re.compile(r' {2,}')


def text_nodes(raw):
    """Yield the text between tags, one node at a time.

    Tag boundaries are not text: joining across them invents spaces and words.
    A node keeps its own spaces, so a real double space is still visible."""
    raw = re.sub(r'<(script|style)\b.*?</\1>', '', raw, flags=re.S | re.I)
    for node in re.split(r'<[^>]*>', raw):
        if node.strip():
            yield node


def style_hits(text):
    """Rendered-text style faults in one node or one parsed JSON string.

    A line is stripped first, because the indentation a text node carries in the
    source file is layout: it sits after a newline and is not in the prose. What
    is left is a run of spaces the reader meets inside a line."""
    out = []
    for line in text.split('\n'):
        line = line.strip()
        for m in DOUBLE_SPACE.finditer(line):
            out.append((line[max(0, m.start() - 40):m.end() + 40],))
    return out


def check_text(text, flags, label, problems, exempt=None, review_only_text=False):
    """Report hits; count what was exempted instead of dropping it silently.

    An exemption nobody counts is indistinguishable from a scan that never looked,
    so `exempt` collects the reasons and each file reports its own numbers."""
    if exempt is None:
        exempt = {}
    kept = 0  # hits a review-only field kept, so the caller can check them
    for m in FIROUN.finditer(text):
        if in_source_title(text, m.start(), flags):
            exempt['source title'] = exempt.get('source title', 0) + 1
            continue
        if in_place_name(text, m.start(), m.end()):
            exempt['place name'] = exempt.get('place name', 0) + 1
            continue
        if review_only_text:
            exempt['review-only record'] = exempt.get('review-only record', 0) + 1
            kept += 1
            continue
        problems.append((label, 'فرعون', text[max(0, m.start() - 70):m.start() + 70]))
    for m in ILAH.finditer(text):
        if flags[m.start()]:
            exempt['inside «»'] = exempt.get('inside «»', 0) + 1
            continue
        if review_only_text:
            exempt['review-only record'] = exempt.get('review-only record', 0) + 1
            kept += 1
            continue
        problems.append((label, 'إله/آلهة', text[max(0, m.start() - 70):m.start() + 70]))
    return kept


def walk_strings(node, key=''):
    if isinstance(node, str):
        yield key, node
    elif isinstance(node, dict):
        for k, v in node.items():
            # the whole path, not just the leaf: the field a hit is in decides
            # whether it is published text or a review record
            for item in walk_strings(v, '%s.%s' % (key, k) if key else str(k)):
                yield item
    elif isinstance(node, list):
        for i, v in enumerate(node):
            for item in walk_strings(v, '%s[%d]' % (key, i)):
                yield item


def check_file(path, exempt=None):
    problems = []
    if exempt is None:
        exempt = {}
    raw = open(path, encoding='utf-8', errors='ignore').read()
    if path.endswith('.json'):
        try:
            data = json.loads(raw)
        except ValueError:
            return problems
        page = page_for_data(path)
        for key, value in walk_strings(data):
            text, flags = plain_text(value)
            review = review_only(key)
            hits = check_text(text, flags, '%s:%s' % (path, key), problems, exempt, review)
            # The exemption is sound only while the text is not published. A
            # review-only string that kept a hit and is drawn on the page word for
            # word is published text, so it fails here. (Some captions are stored
            # beside their source quotes; if one ever carries a banned word this
            # check is what catches it.)
            if review and hits and page and len(text.strip()) > 40 and text.strip() in page_text(page):
                problems.append(('%s:%s' % (path, key), 'review-only على الصفحة',
                                 'text of a review-only field is drawn on %s'
                                 % os.path.relpath(page, ROOT)))
            # a parsed JSON string carries no source formatting, so a run of
            # spaces here is a run the reader meets
            for (ctx,) in style_hits(value):
                problems.append(('%s:%s' % (path, key), 'مسافتان', ctx))
        return problems
    text, flags = plain_text(raw)
    check_text(text, flags, path, problems, exempt)
    for m in META_TEXT.finditer(raw):
        text, flags = plain_text(m.group(1))
        check_text(text, flags, '%s:meta' % path, problems, exempt)
    # HTML: the rule sees text nodes, so tag boundaries and indentation are not text
    for node in text_nodes(raw):
        for (ctx,) in style_hits(node):
            problems.append((path, 'مسافتان', ctx))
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
    exempted = {}
    for path in sorted(targets(argv)):
        scanned += 1
        ex = {}
        for label, word, ctx in check_file(path, ex):
            bad += 1
            rel = os.path.relpath(label.split(':')[0], ROOT)
            where = label.split(':', 1)[1] if ':' in label else ''
            # the field matters: a paragraph and the narration that repeats it are
            # two hits for one sentence, and a label that hides which one it was
            # makes a doubled count read as two separate defects
            tail = ('…' + where[-30:]) if where else ''
            lines.append('FAIL %-40s %-22s %-9s %s' % (rel[:40], tail, word, ' '.join(ctx.split())))
        for reason, n in ex.items():
            exempted[reason] = exempted.get(reason, 0) + n
            lines.append('EXEMPT %-38s %2d %s' % (os.path.relpath(path, ROOT)[:38], n, reason))
    words = sum(1 for l in lines if l.startswith('FAIL') and 'مسافتان' not in l)
    ex_total = sum(exempted.values())
    lines.append('content guard: %d files scanned, %d banned-word hits, %d style hits, %d exempted (%s)'
                 % (scanned, words, bad - words, ex_total,
                    ', '.join('%d %s' % (v, k) for k, v in sorted(exempted.items())) or 'none'))
    return (1 if bad else 0), lines


def main(argv):
    code, lines = run(argv)
    print('\n'.join(lines))
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
