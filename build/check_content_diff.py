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

TAG = re.compile(r'<[^>]+>')
# A tag that only styles a run inside a sentence is not a word boundary: <span dir="ltr">946/45
# </span>ق.م is one token to a reader. Block tags are boundaries, inline ones are not.
INLINE = re.compile(r'</?(span|b|i|em|strong|a|sup|sub|small|mark|abbr|code|wbr|br)\b[^>]*>', re.I)
DROP = re.compile(r'<(script|style)\b.*?</\1>', re.S | re.I)


# The badge and its legend are the page's own furniture, not its content: a flag that marks a
# sentence as sourced is not a word the reader can lose. Removed before counting so the gate
# speaks about prose only.
UI_PHRASES = ('محل خلاف', 'دليل العلامات')
UI_WORDS = {'موثّق'}


def visible_text(html):
    s = DROP.sub(' ', html)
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
    for raw in visible_text(html).split():
        t = raw.strip(EDGE)
        if t and t not in UI_WORDS:
            out[t] += 1
    return out


def lost(base_html, tree_html):
    b, t = tokens(base_html), tokens(tree_html)
    return b - t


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


def load_baseline(path):
    """Approved losses, one per line: page<TAB>token<TAB>count. Nothing is approved wholesale:
    a token that starts going missing on a page is a new loss and fails."""
    ok = {}
    if not path or not os.path.exists(path):
        return ok
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        page, token, n = line.split('\t')
        ok.setdefault(page, Counter())[token] = int(n)
    return ok


def cmd_check(a):
    base = a.base
    approved = load_baseline(a.baseline)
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
        got = lost(old.stdout, open(p, encoding='utf-8', errors='replace').read())
        if got and p in approved:
            got -= approved[p]
            got = +got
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
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()
    return cmd_self_test(a) if a.self_test else cmd_check(a)


if __name__ == '__main__':
    sys.exit(main())
