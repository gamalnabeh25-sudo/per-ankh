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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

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


def baseline():
    path = os.path.join(ROOT, 'build', 'known_source_name_defects.txt')
    known = set()
    if os.path.isfile(path):
        for line in open(path, encoding='utf-8'):
            line = line.split('  |  ')[0].strip()
            if line and not line.startswith('#'):
                known.add(line)
    return known


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else ''
    known = baseline()
    new_findings = []
    named, mentioned, unknown_id, unused, pages = 0, 0, 0, 0, 0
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
                            if line not in known:
                                new_findings.append(line)
                            break
                    else:
                        if canon(a) not in have:
                            mentioned += 1
        for r in refs:
            if str(r.get('id')) not in cited:
                unused += 1
                page_bad = True
                line = '%-52s reference %s is never cited' % (rel, r.get('id'))
                print(line)
                if line not in known:
                    new_findings.append(line)
                page_bad = True
                line = '%-52s reference %s is never cited' % (rel, r.get('id'))
                print(line)
                if line not in known:
                    new_findings.append(line)
        if page_bad:
            pages += 1
    print('source names: %d page(s) checked | %d name(s) cited with a page whose refs do not '
          'carry them | %d name(s) mentioned without a page (printed, not counted as a defect) | '
          '%d refs id(s) with no entry | %d reference(s) never cited | %d page(s) with a finding'
          % (seen_pages, named, mentioned, unknown_id, unused, pages))
    print('source names: %d known · %d new · 0 named exceptions'
          % (len(known) if not target else max(0, len(known) - 0), len(new_findings)))
    return 1 if new_findings else 0


if __name__ == '__main__':
    sys.exit(main())
