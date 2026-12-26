#!/usr/bin/env python3
"""Source names on a page: named in the body, present in the section's refs, used.

Three measures, printed as numbers, no named exceptions:

  1. a source named in a paragraph whose refs do not include a reference that names it
  2. a refs id used by a paragraph that has no entry in the page's references
  3. a reference entry that no paragraph cites

A name counts as named when the author's name appears in the paragraph text and the
reference citation carries the same name. Anything else is a guess, and a guess here
is what put a Sleem Hassan sentence on a Saleh reference.
"""
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# How many bare mentions to print by name. 20 is a page of output, not a sample.
MENTION_PRINT = 20

# A name is a source for a sentence when a verb of saying sits next to it. «يقول ويلكنسون إن…»
# is a claim the reader cannot follow without a page; «لم نجد في المصادر…» is prose with a
# name in it. Counting both as one number («255 mentioned without a page») read as «all of it
# is passing prose» on 23 Dec 2026, and 47 of the 255 were claims.
CLAIM_BEFORE = re.compile(r'(يقول|يرى|ذكر|أورد|يرجّح|يرجح|عند|حسب|نقل|أشار|قال)\s*$')
CLAIM_AFTER = re.compile(r'^\s*(يقول|يرى|ذكر|أورد|قال|نقل|أشار|حسب|عند)')

# Names that appear in the site's references today. A name outside this list is not
# checked; adding one is a decision, and it prints in the header so it stays visible.
AUTHORS = [
    'سليم حسن', 'عبد الحليم نور الدين', 'نور الدين', 'عبد العزيز صالح', 'صالح',
    'زاهي حواس', 'حواس', 'محمد بيومي مهران', 'مهران',
    'ويلكنسون', 'جاردنر', 'إيمري', 'هيز', 'برستد', 'بترى', 'لوكاس', 'لور',
    'إرمان', 'بورخارت', 'فخري', 'أحمد فخري',
    # مانيتون and هيرودوت are sources the books quote, never entries in a page's
    # references; a page number after them belongs to the book that reports them.
]


def canon(name):
    if 'نور الدين' in name:
        return 'نور الدين'
    if 'صالح' in name:
        return 'صالح'
    if 'حواس' in name:
        return 'حواس'
    if 'مهران' in name:
        return 'مهران'
    return name


def files(target):
    if target:
        p = os.path.join(ROOT, target)
        # data carries the refs; a page directory is mapped to its data directory
        for root in (p, os.path.join(ROOT, 'data', target)):
            if os.path.isdir(root):
                for base, _, names in os.walk(root):
                    for n in sorted(names):
                        if n.endswith('.json'):
                            yield os.path.join(base, n)
        if os.path.isdir(p) or os.path.isdir(os.path.join(ROOT, 'data', target)):
            return
        if os.path.isfile(p):
            yield p
            return
    data = os.path.join(ROOT, 'data')
    for base, _, names in os.walk(data):
        for n in sorted(names):
            if n.endswith('.json'):
                yield os.path.join(base, n)


def baseline(path):
    """The lines this gate already knows, each with an owner and a date.

    The date is a deadline, not a permission: a line past its `by:` is dropped, its finding
    counts as new and the gate fails. Before 23 Dec 2026 the file carried the words
    «measured, not yet fixed» and no owner and no date, so every line was permanent and
    nothing here would ever have expired.

    A missing baseline file stops the run instead of meaning «nothing is known»: the old
    `if not os.path.isfile(path): return known` turned a deleted file into a wall of new
    findings, and a wall of new findings gets a gate bypassed rather than read.
    """
    known = set()
    if not os.path.isfile(path):
        print('BASELINE MISSING: %s' % path)
        sys.exit(2)
    today = time.strftime('%Y-%m-%d')
    for n, raw in enumerate(open(path, encoding='utf-8'), 1):
        if not raw.strip() or raw.startswith('#'):
            continue
        key, _, rest = raw.partition('  |  ')
        key = key.strip()
        if not key:
            continue
        fields = dict((k, v.strip()) for k, v in
                      re.findall(r'(owner|by)\s*:\s*([^|]+)', rest))
        by, owner = fields.get('by', ''), fields.get('owner', '')
        if not by or not owner:
            print('BASELINE UNOWNED line %d: %s' % (n, key[:70]))
            continue
        if by < today:
            print('BASELINE EXPIRED %-52s by: %s  owner: %s' % (key[:52], by, owner))
            continue
        known.add(key)
    return known


def parse_args(argv):
    """The call line says which baseline it trusts, and the gate reads that file.

    Until 26 Dec 2026 this script took no options at all: `sys.argv[1]` was read as a
    target path, so `--baseline build/known_source_name_defects.txt --strict-baseline`
    silently became a target called «--baseline» that does not exist, fell through to a
    walk of all of data/, and the hardcoded baseline was used anyway. The call line and
    the behaviour agreed by luck, which is not the same as agreeing.
    """
    import argparse
    ap = argparse.ArgumentParser(description='Source names on a page: named, carried by a ref, cited.')
    ap.add_argument('target', nargs='?', default='',
                    help='one page, data dir or json file; default: every page')
    ap.add_argument('--baseline', default=os.path.join(ROOT, 'build', 'known_source_name_defects.txt'),
                    help='the known-defect lines this run is allowed; missing file stops the run')
    ap.add_argument('--strict-baseline', action='store_true',
                    help='fail when a baseline line matches nothing on this tree '
                         '(already the behaviour; the flag records that the call relies on it)')
    return ap.parse_args(argv)


def main():
    args = parse_args(sys.argv[1:])
    target = args.target
    known = baseline(args.baseline)
    new_findings = []
    produced = set()
    named, mentioned, unknown_id, unused, pages = 0, 0, 0, 0, 0
    claims = 0
    mentions = []
    seen_pages = 0
    for path in files(target):
        try:
            d = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        secs, refs = d.get('sections'), d.get('references')
        if not isinstance(secs, list) or not isinstance(refs, list) or not refs:
            continue
        seen_pages += 1
        rel = os.path.relpath(path, ROOT)
        by_id = {str(r.get('id')): r for r in refs}
        cited = set()
        page_bad = False
        for sec in secs:
            for par in sec.get('paragraphs') or []:
                text = par.get('text') or ''
                ids = [str(i) for i in (par.get('refs') or [])]
                cited.update(ids)
                for i in ids:
                    if i not in by_id:
                        unknown_id += 1
                        page_bad = True
                        line = '%-52s %s refs id %s has no entry' % (rel, sec.get('id'), i)
                        print(line)
                        produced.add(line)
                        if line not in known:
                            new_findings.append(line)
                        line = '%-52s %s refs id %s has no entry' % (rel, sec.get('id'), i)
                        print(line)
                        if line not in known:
                            new_findings.append(line)
                have = {canon(a) for i in ids if i in by_id
                        for a in AUTHORS if a in (by_id[i].get('citation') or '')}
                for a in AUTHORS:
                    if a not in text:
                        continue
                    # a name followed by a page is the author being cited for that page;
                    # a bare mention can be a source quoted inside another work (Manetho
                    # in Sleem), so it prints as a number and does not fail the run.
                    if re.search(re.escape(a) + r'\s*\([^)]{0,18}ص', text):
                        if canon(a) not in have:
                            named += 1
                            page_bad = True
                            line = ('%-52s %s cites %s with a page, refs %s do not carry it'
                                    % (rel, sec.get('id'), a, ids or '[]'))
                            print(line)
                            produced.add(line)
                            if line not in known:
                                new_findings.append(line)
                            break
                    else:
                        if canon(a) not in have:
                            mentioned += 1
                            # A count with no names is a number that reads like a fact and
                            # is not one (23 Dec 2026: «255 mentioned without a page» and
                            # nobody could say who). The first MENTION_PRINT are printed
                            # with their page and section, and the rest stay a count.
                            i = text.find(a)
                            is_claim = bool(CLAIM_BEFORE.search(text[max(0, i - 9):i])
                                            or CLAIM_AFTER.match(text[i + len(a):i + len(a) + 10]))
                            if is_claim:
                                claims += 1
                            mentions.append((is_claim, rel, str(sec.get('id')), a,
                                             text[max(0, i - 45):i + len(a) + 55]))
        for r in refs:
            if str(r.get('id')) not in cited:
                unused += 1
                page_bad = True
                line = '%-52s reference %s is never cited' % (rel, r.get('id'))
                print(line)
                produced.add(line)
                if line not in known:
                    new_findings.append(line)
                page_bad = True
                line = '%-52s reference %s is never cited' % (rel, r.get('id'))
                print(line)
                if line not in known:
                    new_findings.append(line)
        if page_bad:
            pages += 1
    ordered = [x for x in mentions if x[0]] + [x for x in mentions if not x[0]]
    for is_claim, rel_, sec_, who, snip in ordered[:MENTION_PRINT]:
        print('  %s %-46s %-4s %-22s %s'
              % ('CLAIM  ' if is_claim else 'MENTION', rel_, sec_, who, snip[:60]))
    if len(ordered) > MENTION_PRINT:
        print('  ... and %d more (not printed)' % (len(ordered) - MENTION_PRINT))
    print('source names: %d page(s) checked | %d name(s) cited with a page whose refs do not '
          'carry them | %d name(s) without a page: %d claim(s) + %d mention(s) (printed, not counted as a defect) | '
          '%d refs id(s) with no entry | %d reference(s) never cited | %d page(s) with a finding'
          % (seen_pages, named, mentioned, claims, mentioned - claims, unknown_id, unused, pages))
    # A baseline line that matches nothing is a gate pretending somebody is watching: the
    # defect it names is gone, the count still says «31 known», and the next reader works on
    # something that is not broken. Same rule as check_reference_order: stale fails.
    # Skipped on a single-target run, where the other pages' findings are simply not read.
    stale = sorted(known - produced) if not target else []
    for key in stale:
        print('STALE %-70s matches no finding on this tree: drop the line' % key[:70])
    print('source names: %d known · %d new · %d stale · 0 named exceptions'
          % (len(known) if not target else max(0, len(known) - 0), len(new_findings), len(stale)))
    return 1 if (new_findings or stale) else 0


if __name__ == '__main__':
    sys.exit(main())
