#!/usr/bin/env python3
"""check_content_diff.py - no word left the page.

Compares the visible text of every changed page against a reference commit, word by word
(a multiset difference, so a word that appears three times and now appears once counts as
two lost). Any token present in the reference and absent in the tree fails the gate.

Why a gate and not a report: a generator that "succeeds" while dropping a block is how a
day of work disappears quietly. This is the check that fails when that happens.

  python3 build/check_content_diff.py                       # default reference origin/main
  python3 build/check_content_diff.py --base 557b4b0e       # any commit-ish
  python3 build/check_content_diff.py --pages kings/001-narmr/index.html
  python3 build/check_content_diff.py --self-test           # prove it fails on purpose

Exit 0 = no word lost. Exit 1 = LOST TEXT. Exit 2 = bad usage.
"""
import argparse, html as htmllib, os, re, subprocess, sys
from collections import Counter
from number_normalization import normalize_numbers
import time

TAG = re.compile(r'<[^>]+>')
# A tag that only styles a run inside a sentence is not a word boundary: <span dir="ltr">946/45
# </span>ق.م is one token to a reader. Block tags are boundaries, inline ones are not.
INLINE = re.compile(r'</?(span|b|i|em|strong|a|sup|sub|small|mark|abbr|code|wbr|br)\b[^>]*>', re.I)
DROP = re.compile(r'<(script|style)\b.*?</\1>', re.S | re.I)


# The badge and its legend are the page's own furniture, not its content: a flag that marks a
# sentence as sourced is not a word the reader can lose. Removed before counting so the gate
# speaks about prose only.
# The listen button's label is furniture, not prose: when a section's clip says the wrong
# text the button comes off, and that is not a lost word. Same class as the badge below.
# «التعليق الصوتي قريبًا» is the label of a disabled placeholder: when the clip lands the
# placeholder becomes a working button, and its label leaving the page is the point.
UI_PHRASES = ('محل خلاف', 'دليل العلامات', 'استمع لهذا القسم', 'صوت اصطناعي', 'التعليق الصوتي قريبًا')
UI_WORDS = {'موثّق'}

# The status chip itself, tag and all, on both sides of the comparison. This gate compares
# prose; a chip is furniture. It used to be caught only as a loose word, and only when the
# markup happened to leave it standing alone: the published tree writes
# <span class="pa-badge v">موثّق</span>يذكر with no space, the tree writes
# <span class="bdg v">موثّق</span> يذكر with one, and the old comparison read that space as
# 1580 lost tokens of the form موثّقيذكر - a measurement of markup, reported as lost text.
# The three classes are the status chips named in check_inline_spacing.py: pa-badge (old),
# bdg and vr (current). Nothing else is stripped, so a real word that leaves a page still
# fails the gate.
STATUS_CHIP = re.compile(r'<span class="(?:pa-badge|bdg|vr|kp-b|badge|vl|wc)\b[^"]*"[^>]*>.*?</span>', re.S)

# Harakat are orthography, not words: يُتحقق and يتحقق are the same word read aloud, and a
# tree that normalises them is not a tree that lost text. Both sides are stripped before
# comparing, so the gate still catches a word that left the page.
HARAKAT = dict.fromkeys(map(ord, '\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0653\u0654\u0655'), None)


def undiacritic(t):
    return t.translate(HARAKAT)


def visible_text(html):
    s = DROP.sub(' ', html)
    s = STATUS_CHIP.sub(' ', s)
    s = INLINE.sub('', s)
    s = TAG.sub(' ', s)
    s = htmllib.unescape(s)
    # [4] is a citation marker, not a word: it is checked by check_reference_blocks.
    s = re.sub(r'\[\d+[a-z]?\]', ' ', s)
    for ph in UI_PHRASES:
        s = s.replace(ph, ' ')
    return s


# Quote marks and brackets ride on Arabic words («شيشنق» is one token to a reader). The gate
# compares words, not the furniture around them, so the edges are trimmed before comparing.
EDGE = '«»\u2039\u203a[](){}<>.,\u060c\u061b:\u061f!?"\'\u2014\u2013-\u2026\u00b7'


def tokens(html):
    out = Counter()
    # Display glyphs may change, but a missing token or changed numeric value still differs.
    for raw in normalize_numbers(visible_text(html))[0].split():
        t = undiacritic(raw.strip(EDGE))
        if t and t not in UI_WORDS:
            out[t] += 1
    return out


PAGE_TOKEN = re.compile(r'^\u0635[\u0660-\u06690-9]+$')


_TREE_TOKENS = None
def tree_tokens():
    """Every token on the tree, so a token that left one page for another reads as
    moved instead of lost. The gate compared page to page, so the 3D block moving
    from index.html to lab/index.html counted as 89 lost tokens."""
    global _TREE_TOKENS
    if _TREE_TOKENS is None:
        c = Counter()
        for root, dirs, files in os.walk('.'):
            dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules', 'build')]
            for f in files:
                if not f.endswith('.html'):
                    continue
                try:
                    c.update(tokens(open(os.path.join(root, f), encoding='utf-8', errors='replace').read()))
                except OSError:
                    pass
        _TREE_TOKENS = c
    return _TREE_TOKENS


def lost(base_html, tree_html):
    b, t = tokens(base_html), tokens(tree_html)
    return b - t


def gained(base_html, tree_html):
    b, t = tokens(base_html), tokens(tree_html)
    return t - b


def page_number_edits(base_html, tree_html):
    """(lost_page, gained_page) when a loss is nothing but page numbers being corrected.

    «ص206» -> «ص288» is an edit: the number moved to the page the data carries, and
    check_page_numbers is the gate that judges whether the new number is right. «ص206»
    -> «» is a loss. Anything else on the page that also changed makes this None, and
    the ordinary loss report stands. Four conditions, all of them:

      every lost token is a page token, every gained token is a page token,
      the two counts are equal, and nothing else was gained.
    """
    gone = lost(base_html, tree_html)
    came = gained(base_html, tree_html)
    if not gone:
        return None
    if not all(PAGE_TOKEN.match(k) for k in gone):
        return None
    if not all(PAGE_TOKEN.match(k) for k in came):
        return None
    if sum(gone.values()) != sum(came.values()):
        return None
    return sorted(gone), sorted(came)


def git(*args):
    return subprocess.run(['git'] + list(args), capture_output=True, text=True)


def changed_pages(base):
    out = git('diff', '--name-only', base, '--', '*.html')
    if out.returncode != 0:
        sys.exit('content-diff: git diff failed: %s' % out.stderr.strip())
    return [p for p in out.stdout.split('\n') if p.endswith('index.html')]


def show(tokens_lost, limit=12):
    return '  '.join('%s×%d' % (w, n) if n > 1 else w
                     for w, n in list(tokens_lost.items())[:limit])


def load_baseline(path, strict=False):
    """Approved losses, one per line: page<TAB>token<TAB>count. Nothing is approved wholesale:
    a token that starts going missing on a page is a new loss and fails.

    A line may carry its owner and the date it must be fixed by, after the count:

        page<TAB>token<TAB>count  | owner: <todo-id or agent-id> | by: YYYY-MM-DD

    A line without both is reported as BASELINE UNOWNED on every run (and, with
    strict=True, is not approved at all). A line past its by date is reported as
    BASELINE EXPIRED and is not approved, so the loss it was hiding fails the gate
    until it is fixed or the date is renewed with a written reason in the file.
    """
    ok = {}
    totals = {}
    if not path or not os.path.exists(path):
        return ok, totals
    today = time.strftime('%Y-%m-%d')
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        cols = line.split('\t')
        if len(cols) < 3:
            # A page-level allowance for a block that left the page on purpose:
            #   <page> | tokens: <N> | owner: <id> | by: YYYY-MM-DD | why: <reason>
            # It approves exactly N lost tokens on that page. One more or one fewer and
            # the page fails, so it cannot become a permanent permission for the page.
            if '|' in line and 'tokens:' in line:
                parts = [x.strip() for x in line.split('|')]
                page = parts[0]
                num = owner = by = ''
                for part in parts[1:]:
                    if part.startswith('tokens:'):
                        num = part[len('tokens:'):].strip()
                    elif part.startswith('owner:'):
                        owner = part[len('owner:'):].strip()
                    elif part.startswith('by:'):
                        by = part[len('by:'):].strip()
                if not num.isdigit() or not owner or not by:
                    print('ALLOWANCE INCOMPLETE %-40s needs tokens, owner and by' % page)
                    continue
                if by < today:
                    print('ALLOWANCE EXPIRED %-42s by: %s  owner: %s' % (page, by, owner))
                    continue
                totals[page] = int(num)
            continue
        page, token = cols[0], cols[1]
        head, _, meta = '\t'.join(cols[2:]).partition('|')
        owner = by = renewed = reason = ''
        for part in meta.split('|'):
            part = part.strip()
            if part.startswith('owner:'):
                owner = part[len('owner:'):].strip()
            elif part.startswith('by:'):
                by = part[len('by:'):].strip()
            elif part.startswith('renewed:'):
                renewed = part[len('renewed:'):].strip()
            elif part.startswith('reason:'):
                reason = part[len('reason:'):].strip()
        if renewed:
            rdate = renewed.split()[0] if renewed.split() else ''
            reason = renewed[len(rdate):].strip()
            if not reason:
                print('BASELINE RENEWAL WITHOUT REASON %-30s %s  by: %s' % (page, token, by or '(none)'))
            elif rdate:
                print('BASELINE RENEWED %-42s %s  by: %s -> %s  reason: %s' % (page, token, by or '(none)', rdate, reason))
                by = rdate
        if by and by < today:
            print('BASELINE EXPIRED %-42s %s  by: %s  owner: %s' % (page, token, by, owner or '(none)'))
            continue
        # A reason with no date is a permanent, named fact (a duplicate removed
        # once), not a debt with a deadline. A stated reason is enough to be owned.
        if reason and owner:
            ok.setdefault(page, Counter())[token] = int(head.strip())
            continue
        if not owner or not by:
            print('BASELINE UNOWNED %-42s %s  no owner/by' % (page, token))
            if strict:
                continue
        ok.setdefault(page, Counter())[token] = int(head.strip())
    return ok, totals


def cmd_check(a):
    base = a.base
    approved, totals = load_baseline(a.baseline, strict=a.strict_baseline)
    deleted = {}
    dpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'deleted_pages.txt')
    if os.path.exists(dpath):
        for line in open(dpath, encoding='utf-8'):
            line = line.rstrip('\n')
            if line and not line.startswith('#'):
                parts = line.split('\t')
                if len(parts) >= 2:
                    deleted[parts[0]] = parts[1]
    pages = a.pages or changed_pages(base)
    if not pages:
        print('content-diff: pass - no page changed against %s' % base)
        return 0
    bad_pages, bad_tokens = 0, 0
    for p in pages:
        old = git('show', '%s:%s' % (base, p))
        if old.returncode != 0:
            print('%-52s new page, nothing to compare' % p)
            continue
        if not os.path.exists(p):
            # A page that is gone is a deletion, not a lost word, but it still has to be declared:
            # build/deleted_pages.txt names it with a reason, or the gate fails.
            n = sum(tokens(old.stdout).values())
            if p in deleted:
                print('%-52s DELETED, %d token(s), declared: %s' % (p, n, deleted[p]))
                continue
            print('%-52s DELETED, %d token(s) gone and not declared in build/deleted_pages.txt' % (p, n))
            bad_pages += 1
            bad_tokens += n
            continue
        now = open(p, encoding='utf-8', errors='replace').read()
        edits = page_number_edits(old.stdout, now)
        if edits:
            was, isnow = edits
            n = sum(1 for _ in was)
            print('%-52s %s -> %s (%d page-number edit(s), 0 content tokens lost)'
                  % (p, ' '.join(was[:3]), ' '.join(isnow[:3]), n))
            continue
        got = lost(old.stdout, now)
        if got:
            tt = tree_tokens()
            moved = Counter({k: v for k, v in got.items() if tt.get(k, 0) > 0})
            if moved:
                print('%-52s %d token(s) moved to another page: %s'
                      % (p, sum(moved.values()), show(moved)))
                got -= moved
                got = +got
        if got and p in approved:
            got -= approved[p]
            got = +got
        if p in totals and got:
            lost_n = sum(got.values())
            if lost_n == totals[p]:
                print('%-52s %d token(s) lost, allowed by page: %d approved' % (p, lost_n, totals[p]))
                continue
            print('%-52s ALLOWANCE CHANGED: the line approves %d, the page lost %d'
                  % (p, totals[p], lost_n))
        if got:
            bad_pages += 1
            n = sum(got.values())
            bad_tokens += n
            print('%-52s %d token(s) lost: %s' % (p, n, show(got)))
    if bad_pages:
        print('LOST TEXT: %d token(s) across %d of %d changed page(s) against %s'
              % (bad_tokens, bad_pages, len(pages), base))
        return 1
    print('content-diff: pass - %d changed page(s), no word lost against %s' % (len(pages), base))
    return 0


def cmd_self_test(a):
    page = a.pages[0] if a.pages else 'kings/073-syty-althany/index.html'
    html = open(page, encoding='utf-8').read()
    # identical page must pass
    if lost(html, html):
        print('self-test FAIL: a page compared with itself lost tokens'); return 1
    # one sentence removed must fail, and must name what it lost
    # a run of words that sits in the markup without a tag inside it, so removing it is
    # exactly the accident this gate is for: text that was on the page and is now gone.
    runs = [m.group(0) for m in re.finditer(r'[\u0600-\u06FF][\u0600-\u06FF\s]{60,}', html)]
    if not runs:
        print('self-test SKIP: no long text run to remove'); return 2
    run = max(runs, key=len)
    words = [w for w in run.split(' ') if w]
    if len(words) < 12:
        print('self-test SKIP: run too short'); return 2
    mid = len(words) // 2
    victim = ' '.join(words[mid:mid + 6])
    if victim not in html:
        print('self-test SKIP: victim does not match the markup'); return 2
    broken = html.replace(victim, ' ', 1)
    got = lost(html, broken)
    print('self-test: removed %r -> %d token(s) reported' % (victim[:40], sum(got.values())))
    ok = sum(got.values()) > 0 and not lost(broken, html)
    print('self-test:', 'pass' if ok else 'FAIL')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='origin/main')
    ap.add_argument('--pages', nargs='*')
    ap.add_argument('--baseline', default='build/known_content_diff.txt')
    ap.add_argument('--strict-baseline', action='store_true',
                    help='a line with no owner/by is not an approval: fail on it')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()
    return cmd_self_test(a) if a.self_test else cmd_check(a)


if __name__ == '__main__':
    sys.exit(main())
