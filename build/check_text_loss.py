#!/usr/bin/env python3
"""A page that loses a sentence, said as the sentence.

`check_content_diff` counts tokens, and a token count cannot tell a sentence that
was deleted from one that was rewritten in another source's words. On the 19 Dec
references patch it reported 161 lost tokens on two pages; a table of judgements
found 8 sentences actually gone, and 153 that came back with the same meaning in
Salim Hassan's wording instead of Britannica's. A counter that overstates by 20x
teaches everyone to ignore it, and a counter that is ignored cannot stop the 8.

So this compares sentences, not tokens:

  * a sentence present before and absent after is a LOSS, printed in full;
  * a lost sentence with a close counterpart among the added ones is a REWRITE,
    printed as both sides, because a change of wording is not a loss;
  * a sentence only in the after tree is an ADDITION.

Absence counts as much as presence: a loss is a sentence that used to be there,
not a token that moved. Tashkeel is kept, because stripping it would swallow a
real difference.

  python3 build/check_text_loss.py --before OLD_TREE --after NEW_TREE
  python3 build/check_text_loss.py --before a/index.html --after b/index.html
"""
import argparse
from collections import Counter
import datetime
import difflib
import html as htmllib
import os
import re
import sys

from number_normalization import normalize_numbers

BLOCK = re.compile(r'</(?:p|li|h[1-6]|div|section|article|td|th|figcaption|blockquote|summary|dd|dt)>|<br\s*/?>', re.I)
SCRIPT = re.compile(r'<script\b.*?</script>', re.S | re.I)
STYLE = re.compile(r'<style\b.*?</style>', re.S | re.I)
TAG = re.compile(r'<[^>]+>')
SENT_END = re.compile(r'(?<=[.؟?!])[\s\u00a0]+')
REWRITE = 0.80
ARABIC = re.compile(r'[\u0621-\u064a]')
CITATION = re.compile(r'^\[?[\d\s\[\]،,.]+\]?$')


def noise(s):
    """A citation marker or a bare source label is not a sentence a reader reads.

    «[5] [6]» and «Britannica: Hathor» are furniture: they change whenever the source
    list changes, and counting them as lost sentences buries the real ones.
    """
    if CITATION.match(s):
        return True
    if not ARABIC.search(s) and len(s.split()) <= 6:
        return True
    return False


def visible(html):
    h = SCRIPT.sub(' ', html)
    h = STYLE.sub(' ', h)
    h = BLOCK.sub('\n', h)
    # An inline tag is not a word boundary. «(ص<span>144–146</span>)» stores «(ص144–146)»,
    # and putting a space where the tag was invents two characters that the page does not
    # contain — which is how a correct record read as wrong on 20 Dec 2026. Block tags
    # above are the only real boundaries, because that is where a reader breaks a line.
    h = TAG.sub('', h)
    h = htmllib.unescape(h).replace('\u00a0', ' ')
    return h


def sentences(html):
    out = []
    for line in visible(html).split('\n'):
        line = re.sub(r'[ \t]+', ' ', line).strip()
        if not line:
            continue
        for s in SENT_END.split(line):
            s = s.strip()
            # A citation marker is furniture, and once an inline tag is removed without a
            # space it lands glued to the sentence: «…ابن آوى.[5]». Dropping it here keeps
            # the reader's sentence the unit of comparison, whether the markup spaced it
            # out or not.
            s = re.sub(r'(\s*\[\d+\])+\s*$', '', s).strip()
            if s and not noise(s):
                out.append(s)
    return out


def norm(s):
    # In the same text, 10 and ١٠ are the same value, not a deletion and addition.
    return re.sub(r'\s+', ' ', normalize_numbers(s)[0]).strip()


def number_inventory(parts):
    # Count repeated numeric tokens too. The sentence maps are sets, and would
    # miss a duplicate number that disappeared from otherwise identical text.
    return Counter(token for s in parts for token in normalize_numbers(s)[1])


def clean_baseline(s):
    """A sentence in the allowance file may be copied from the HTML source by hand.

    Then it carries what the source carries and the page does not: entities (&#171;,
    &nbsp;), the tags around a link, a non-breaking space. The page side strips all
    of that before comparing, so the file side has to as well or a correct line reads
    as a mismatch and the record gets blamed for the format it was written in.
    """
    s = TAG.sub(' ', s)
    s = htmllib.unescape(s).replace('\u00a0', ' ')
    return norm(s)


def locate_replacement(rep, r):
    """Where the sentence that carries the claim now sits on the page.

    A rewrite can land in more than one sentence — the page may say it in two. Then the
    cell holds both, and every one of them has to be on the page before the line counts
    as proven. Returning the first index and a range keeps the print honest: «#19-#20»
    says two sentences carry it, not that one does.
    """
    if not rep:
        return None, None
    idx = r['index_after'].get(norm(rep))
    if idx is not None:
        return idx, '#%d' % idx
    parts = [norm(x) for x in sentences(rep) if norm(x)]
    if len(parts) < 2:
        return None, None
    found = [r['index_after'].get(x) for x in parts]
    if any(f is None for f in found):
        return None, None
    if found == list(range(found[0], found[0] + len(found))):
        return found[0], '#%d-#%d' % (found[0], found[-1])
    return found[0], '#%d+%d' % (found[0], len(found))


def known_lines(path):
    """Deletions the site has already accepted, one line each, with a verdict.

    A line is
        page | sentence: <the whole sentence> | kind: approved-removal | why: .. | by: ..
        page | sentence: <the whole sentence> | kind: rewritten | replacement: <the sentence that carries it now> | why: .. | by: ..

    A rewritten line carries the replacement's TEXT, never its number: the number is a
    position on the page, the tool knows the page, and a number typed by hand is a claim
    nobody checked. A rewritten line without a replacement, or with one that is not on
    the page, fails.

    Who writes what: the machine copies, the person decides. Every `sentence` is copied
    character for character from the page as it was before the change — never retyped,
    never cut at a comma, never two sentences in one cell — and every `kind` and `why`
    is a decision by whoever owns the pages. On 19-20 Dec 2026 the references patch was
    accused of 161 lost tokens; counting sentences found 13 gone. A hand-written record
    for those 13 then matched the page on 3 of them: 6 were cut short of the sentence
    they belonged to, 2 carried two sentences in one cell, and one sentence appeared
    twice with two different verdicts. A token count would have passed all of them.

    Reading the file back also makes whoever wrote it re-read the reasons: on the night
    of 19-20 Dec a row said «no Egyptian source» about a claim Salim Hassan states on
    p.163, and the row only got corrected because the file had to be checked against the
    page before it could be signed off.

    Spaces: a run of spaces is the same as one, so both sides are flattened. A missing
    space is not the same, and the record quotes the page as stored — but on 20 Dec 2026
    a line looked like it was missing two spaces when the page had none: «(ص144–146)» is
    what the file stores inside «(ص<span …>144–146</span>)». The fault was in the reader,
    which put a space where an inline tag had been, and the record was right. Inline tags
    are now removed with nothing in their place; only block tags end a sentence. A tool
    that measures a quotation has to quote the same bytes the page stores.

    A line may also carry `due: YYYY-MM-DD`, the day its removal is supposed to be live,
    and `patch: <name>`, the change expected to carry it out — so an OVERDUE line says
    which patch is missing instead of only that a sentence is still there.
    After that day, a sentence still on the page fails as OVERDUE: the record says it was
    removed and the page still says it. Without a date the tool cannot tell «the patch has
    not landed» from «nobody did it», and a note in a report is not a check.

    The verdict is not decoration. «We agreed these thirteen may disappear» is a
    different statement from «five of them are still on the page in another source's
    words», and a flat allowance file would say the first about the second. A line
    with no kind, or a kind that is neither of the two, is a broken line: it fails
    rather than passing quietly.

    A removal the file names is KNOWN and does not fail; a line that matches nothing
    any more is STALE and does fail, so an allowance cannot keep excusing a sentence
    that came back.
    """
    out = {}
    if not path or not os.path.exists(path):
        return out
    all_lines = open(path, encoding='utf-8').read().split('\n')
    # A file may name its columns in a comment before the rows, and then write the rows
    # as plain values in that order. Reading it means reading what it says its columns
    # are, not insisting on the separator or the labels the first writer happened to use.
    order = None
    for l in all_lines:
        if l.strip().startswith('#') and 'page' in l and 'sentence' in l:
            cols = [c.split(':')[-1].strip() for c in l.lstrip('#').strip().split('|')]
            if 'page' in cols and 'sentence' in cols:
                order = cols
                break
    raw_lines = [l for l in all_lines if l.strip() and not l.strip().startswith('#')]
    if order and raw_lines and '\t' not in raw_lines[0] and '|' in raw_lines[0]:
        for raw in raw_lines:
            cells = [c.strip() for c in raw.split('|')]
            if len(cells) < len(order):
                cells += [''] * (len(order) - len(cells))
            row = dict(zip(order, cells))
            page = row.get('page', '')
            if page and '.' not in os.path.basename(page.rstrip('/')):
                page = page.rstrip('/') + '/index.html'
            sent = row.get('sentence')
            if page and sent:
                out[(page, clean_baseline(sent))] = {
                    'line': raw.strip(), 'kind': row.get('kind'),
                    'by_sentence': (row.get('by-sentence') or '').lstrip('#') or None,
                    'replacement': clean_baseline(row['replacement']) if row.get('replacement') else None,
                    'due': (row.get('due') or '').strip() or None,
                    'patch': (row.get('patch') or '').strip() or None}
        return out
    if raw_lines and '\t' in raw_lines[0]:
        # A table with a header row. Whoever decided writes the record in whatever a
        # spreadsheet gives them; the reader's job is to read it, not to make the
        # decision wait on a separator. A page named as a directory is resolved to
        # the page file: «beliefs/anubis» is how a person names the page,
        # «beliefs/anubis/index.html» is how the tree names it.
        head = [c.strip().lower() for c in raw_lines[0].split('\t')]
        for raw in raw_lines[1:]:
            cells = [c.strip() for c in raw.split('\t')]
            row = dict(zip(head, cells))
            page = row.get('page', '')
            if page and '.' not in os.path.basename(page.rstrip('/')):
                page = page.rstrip('/') + '/index.html'
            sent = row.get('sentence')
            if page and sent:
                out[(page, clean_baseline(sent))] = {
                    'line': raw.strip(), 'kind': row.get('kind'),
                    'by_sentence': (row.get('by-sentence') or '').lstrip('#') or None,
                    'replacement': clean_baseline(row['replacement']) if row.get('replacement') else None,
                    'due': (row.get('due') or '').strip() or None,
                    'patch': (row.get('patch') or '').strip() or None}
        return out
    for raw in raw_lines:
        line = raw.strip()
        parts = [p.strip() for p in line.split('|')]
        page = parts[0]
        sent = kind = by_sentence = replacement = due = patch_name = None
        for p in parts[1:]:
            if p.startswith('sentence:'):
                sent = norm(p[len('sentence:'):])
            elif p.startswith('kind:'):
                kind = p[len('kind:'):].strip()
            elif p.startswith('by-sentence:'):
                by_sentence = p[len('by-sentence:'):].strip().lstrip('#')
            elif p.startswith('replacement:'):
                replacement = clean_baseline(p[len('replacement:'):])
            elif p.startswith('due:'):
                due = p[len('due:'):].strip()
            elif p.startswith('patch:'):
                patch_name = p[len('patch:'):].strip()
        if sent:
            out[(page, clean_baseline(sent))] = {'line': line, 'kind': kind,
                                                 'by_sentence': by_sentence,
                                                 'replacement': replacement, 'due': due,
                                                 'patch': patch_name}
    return out


TZ = 'Africa/Cairo'


def today_in(zone):
    """The date where the site's people are, not where the build machine happens to be.

    A due date is a promise about a day in Cairo. Reading the date from a UTC server
    makes OVERDUE appear up to two hours late (and in summer, three), which is the kind
    of quiet skew that turns a check into a coin toss. If the timezone database is not on
    the machine, say so in the output instead of pretending the date is local.
    """
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo(zone)).date().isoformat(), zone
    except Exception as e:
        return (datetime.datetime.now(datetime.timezone.utc).date().isoformat(),
                'UTC — %s unavailable, this is not Cairo time' % type(e).__name__)


def ratio(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def compare(before, after):
    bs = sentences(before)
    as_ = sentences(after)
    bn, an = number_inventory(bs), number_inventory(as_)
    bset = {}
    index = {}
    for i, s in enumerate(bs, 1):
        bset.setdefault(norm(s), s)
        index.setdefault(norm(s), i)
    aset = {}
    index_after = {}
    for i, s in enumerate(as_, 1):
        aset.setdefault(norm(s), s)
        index_after.setdefault(norm(s), i)
    lost = [bset[k] for k in bset if k not in aset]
    added = [aset[k] for k in aset if k not in bset]
    extended, rewritten, removed = [], [], []
    pool = list(added)
    for s in lost:
        n = norm(s)
        # A sentence that came back with a source URL appended is the same sentence:
        # the reference list gained a link, the text did not change. Counted apart from
        # a rewrite, because "the same words plus a link" is not a new wording.
        host = None
        for a in pool:
            na = norm(a)
            if n in na:
                # The sentence came back with text added around it: a source link after a
                # reference, or a button label in front of «صوت اصطناعي». The old words are
                # still there, so it is not a loss; the added text is printed so the reader
                # sees what is new.
                host = (a, na.replace(n, '', 1).strip())
                break
        if host is not None:
            extended.append((s, host[0], host[1]))
            pool.remove(host[0])
            continue
        best, best_r = None, 0.0
        for a in pool:
            r = ratio(n, norm(a))
            if r > best_r:
                best, best_r = a, r
        if best is not None and best_r >= REWRITE:
            rewritten.append((s, best, best_r))
            pool.remove(best)
        else:
            removed.append(s)
    return {'before': len(bs), 'after': len(as_), 'removed': removed,
            'rewritten': rewritten, 'extended': extended, 'added': [a for a in pool],
            'index': index, 'index_after': index_after,
            'number_before': sum(bn.values()), 'number_after': sum(an.values()),
            'number_lost': bn - an, 'number_added': an - bn}


def pages(before_root, after_root):
    if os.path.isfile(before_root) and os.path.isfile(after_root):
        yield before_root, after_root
        return
    for dirpath, _, files in os.walk(before_root):
        if 'index.html' not in files:
            continue
        rel = os.path.relpath(os.path.join(dirpath, 'index.html'), before_root)
        other = os.path.join(after_root, rel)
        if os.path.exists(other):
            yield os.path.join(dirpath, 'index.html'), other


def materialise(rev, root):
    """A published commit is a tree to compare against, not a path someone typed."""
    import subprocess
    import tempfile
    tmp = tempfile.mkdtemp(prefix='textloss-')
    p1 = subprocess.Popen(['git', '-C', root, 'archive', rev], stdout=subprocess.PIPE)
    p2 = subprocess.Popen(['tar', '-x', '-C', tmp], stdin=p1.stdout)
    p1.stdout.close()
    if p2.wait() != 0 or p1.wait() != 0:
        sys.exit('text guard: cannot read %s from the repository at %s' % (rev, root))
    return tmp


def git(root, *args):
    import subprocess
    r = subprocess.run(['git', '-C', root] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('text guard: git %s failed: %s' % (' '.join(args), r.stderr.strip().splitlines()[-1] if r.stderr.strip() else ''))
    return r.stdout.strip()


def resolve_before(arg, root):
    """--before is a tree, a commit, or origin/main; there is no hidden default.

    build/base_commit.txt was tried and dropped: it sat 88 commits behind origin/main
    and a gate reading it answered about a tree from the previous day while believing
    it was guarding today's. origin/main is what the site is built from; if the ref is
    missing the run stops instead of comparing against something else.
    """
    if arg:
        if re.fullmatch(r'[0-9a-f]{7,40}', arg) and os.path.isdir(root):
            print('text guard: before = %s (materialised from the repository)' % arg)
            return materialise(arg, root)
        return arg
    try:
        rev = git(root, 'rev-parse', '--verify', 'origin/main')
    except SystemExit:
        sys.exit('text guard: --before is required and origin/main could not be resolved.\n'
                 '            pass --before <tree|sha>; this gate will not guess a base.')
    print('text guard: before = %s (origin/main)' % rev[:12])
    behind = git(root, 'rev-list', '--count', '%s..HEAD' % rev)
    if behind.isdigit() and int(behind) > 20:
        print('text guard: WARNING the base is %s commits behind HEAD — check that origin/main '
              'is what the live site is built from' % behind)
    return materialise(rev, root)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--before', help='a tree, a commit sha, or nothing for origin/main')
    ap.add_argument('--after', required=True)
    ap.add_argument('--show', type=int, default=5, help='how many items of each kind per page')
    ap.add_argument('--baseline', help='deletions already accepted: page | sentence: .. | why: .. | by: ..')
    ap.add_argument('--quiet-pages', action='store_true', help='only pages with a loss')
    ap.add_argument('--warn-only', action='store_true', help='print everything, exit 0: a report, not a gate')
    ap.add_argument('--today', help='YYYY-MM-DD used for `due:` lines; defaults to today')
    a = ap.parse_args(argv)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    a.before = resolve_before(a.before, here)

    known = known_lines(a.baseline)
    used = set()
    bad = []
    norep = []
    n_pages = n_lost = n_rew = n_add = n_ext = n_known = 0
    n_number_before = n_number_after = n_number_lost = n_number_added = 0
    after_root = os.path.abspath(a.after)
    for b, af in pages(a.before, a.after):
        rel = os.path.relpath(b, a.before)
        r = compare(open(b, encoding='utf-8', errors='replace').read(),
                    open(af, encoding='utf-8', errors='replace').read())
        n_number_before += r['number_before']
        n_number_after += r['number_after']
        lost, added = r['number_lost'], r['number_added']
        if lost or added:
            n_number_lost += sum(lost.values())
            n_number_added += sum(added.values())
            summary = lambda counts: ', '.join('%s×%d' % (k, v) for k, v in counts.most_common(a.show)) or 'none'
            print('NUMBER CHANGE %s | %d before / %d after | absent %s | added %s'
                  % (rel, r['number_before'], r['number_after'], summary(lost), summary(added)))
        if not (r['removed'] or r['rewritten'] or r['extended'] or r['added']):
            continue
        fresh = []
        for s in r['removed']:
            key = (rel, norm(s))
            if key in known:
                used.add(key)
                n_known += 1
                entry = known[key]
                if entry['kind'] == 'rewritten':
                    # The index of the replacement is a fact about the page, so the tool
                    # derives it instead of taking a number from whoever wrote the file.
                    # «We rewrote it into sentence 15» is a claim; finding that sentence
                    # on the page is the proof, and a claim without proof fails here.
                    rep = entry.get('replacement')
                    idx, span = locate_replacement(rep, r)
                    if idx is None:
                        norep.append(entry['line'])
                    else:
                        # «#20 -> #19-#20»: the number before the arrow is the sentence
                        # that left the page, the range after it is the sentence (or run
                        # of sentences) that carries the claim now. A reader who meets
                        # the line in a month should not have to guess which is which.
                        print('  KNOWN rewritten  #%d -> %s' % (r['index'].get(norm(s), 0), span))
                elif entry['kind'] == 'approved-removal':
                    print('  KNOWN removed    #%d' % r['index'].get(norm(s), 0))
                else:
                    bad.append(entry['line'])
            else:
                fresh.append(s)
        # A sentence that came back reworded is not in `removed`, so a baseline line that
        # matches it has to be found here as well. Without this the same line is counted
        # twice: once as REWRITTEN by the compare, and once as STALE because the line
        # never met a removal. That would report a correct record as broken and, worse,
        # push someone to delete the line, leaving the next real removal unrecorded.
        for old_s, _new_s, _score in r['rewritten']:
            key = (rel, norm(old_s))
            if key not in known or key in used:
                continue
            used.add(key)
            n_known += 1
            entry = known[key]
            if entry['kind'] == 'rewritten':
                idx, span = locate_replacement(entry.get('replacement'), r)
                if idx is None:
                    norep.append(entry['line'])
                else:
                    print('  KNOWN rewritten  #%d -> %s (reworded, not removed)'
                          % (r['index'].get(norm(old_s), 0), span))
            elif entry['kind'] == 'approved-removal':
                print('  KNOWN removed    #%d (reworded on the page)' % r['index'].get(norm(old_s), 0))
            else:
                bad.append(entry['line'])
        if a.quiet_pages and not fresh:
            continue
        n_pages += 1
        n_lost += len(fresh)
        n_rew += len(r['rewritten'])
        n_ext += len(r['extended'])
        n_add += len(r['added'])
        print('%s  sentences %d before · %d after | REMOVED %d · REWRITTEN %d · EXTENDED %d · ADDED %d%s'
              % (rel, r['before'], r['after'], len(fresh), len(r['rewritten']),
                 len(r['extended']), len(r['added']),
                 '  (KNOWN %d)' % (len(r['removed']) - len(fresh)) if len(r['removed']) != len(fresh) else ''))
        for s in fresh[:a.show]:
            print('  REMOVED  #%d %s' % (r['index'].get(norm(s), 0), s))
        for old, new, sc in r['rewritten'][:a.show]:
            print('  REWRITTEN #%d %s' % (r['index'].get(norm(old), 0), old))
            print('         -> %s' % new)
        for old, new, tail in r['extended'][:a.show]:
            print('  EXTENDED  %s' % old)
            print('         + %s' % (tail or new))
        for s in r['added'][:a.show]:
            print('  ADDED     %s' % s)
        # A sentence split across two paragraphs is not a rewrite and not a loss: it is
        # the same words the reader now meets in two pieces. Named, not judged, so the
        # reader knows where to look without the tool pretending to decide.
        for s in fresh:
            ws = set(norm(s).split())
            for t in r['added']:
                wt = set(norm(t).split())
                if ws and wt and len(ws & wt) / float(min(len(ws), len(wt))) >= 0.8:
                    print('  SPLIT?    #%d shares its words with an added sentence: %s'
                          % (r['index'].get(norm(s), 0), t[:120]))
        if len(fresh) > a.show:
            print('  ... %d more removed' % (len(fresh) - a.show))
    # A line whose sentence is still on its page is not stale: nothing was lost, the
    # removal the line records has not happened on this tree (yet). Only a line that
    # matches nothing anywhere is stale, because then a real removal went unrecorded.
    stale, present = [], []
    for k, v in known.items():
        if k in used:
            continue
        rel, key = k
        page = os.path.join(after_root, rel)
        if not os.path.isfile(page):
            stale.append(v)            # the page itself is gone: the line cannot be checked
            continue
        here = set(norm(x) for x in sentences(open(page, encoding='utf-8', errors='replace').read()))
        (present if key in here else stale).append(v)
    # A line can name the day its removal is supposed to be live (`due: 2026-12-22`).
    # After that day, a sentence still on the page is a claim that did not happen: the
    # record says it was removed, the page still says it. A note in a report gets read
    # and waved through; this fails, and it is the only way to tell "the patch has not
    # landed yet" from "the record is describing something nobody did".
    today, tz_used = today_in(TZ) if not a.today else (a.today, 'from --today')
    print('text guard: today = %s (%s)' % (today, tz_used))
    overdue = []
    for v in present:
        d = v.get('due')
        if d and d <= today:
            overdue.append(v)
    for v in overdue:
        # The reader has to know what kind of problem this is before reading the sentence:
        # a patch that never landed, or a record describing something nobody did.
        print('OVERDUE  patch %s has not landed: the record says this left the page by %s '
              'and it is still there: %s'
              % (v.get('patch') or 'unknown (the record does not name one)', v['due'], v['line']))
    for line in norep:
        print('REPLACEMENT NOT ON PAGE  %s' % line)
    for line in stale:
        print('STALE  %s' % line['line'])
    for line in bad:
        print('NO VERDICT  %s' % line)
    print('text guard: %d page(s) differ · %d sentence(s) removed · %d rewritten · %d extended · %d added'
          ' · %d known · %d still on the page · %d stale · %d without a verdict'
          ' · %d without a replacement on the page · %d overdue'
          % (n_pages, n_lost, n_rew, n_ext, n_add, n_known, len(present), len(stale),
             len(bad), len(norep), len(overdue)))
    print('text guard: numeric tokens %d before · %d after · %d absent · %d added'
          % (n_number_before, n_number_after, n_number_lost, n_number_added))
    return 0 if a.warn_only else (1 if (n_lost or n_number_lost or n_number_added or stale or bad or norep or overdue) else 0)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
