#!/usr/bin/env python3
"""Refuse a build when the page says more than the data it is built from.

The king pages are rendered from data/kings/<slug>.json. Where the page was edited by
hand and the data was not, a rebuild silently deletes the richer text: the page keeps
the detail until the next render, and then it is gone with nothing to compare against.

check_page_vs_data catches a reference that differs, but it treats every difference the
same. This gate asks a narrower question with a sharper answer: is the page's citation
a strict continuation of the data's? If it is, the data is missing words that the page
carries today, and a rebuild will remove them. That is the case that has no other
witness, so it fails here.

    python3 build/check_data_wider.py            # the whole tree
    python3 build/check_data_wider.py --list     # print every position, then the count

Exit 1 when any page carries a citation the data does not. Exit 0 when the data is at
least as complete as the page everywhere — which is the only state in which rebuilding
from data cannot lose a word.
"""
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LI = re.compile(r'<li id="(r\d+)">(.*?)</li>', re.S)
NUM = re.compile(r'^\s*\[\d+\]\s*')


def norm(t):
    """The same normalisation check_page_vs_data uses, so the two agree on equality."""
    t = html.unescape(t)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s*([،:.؛\-–—])\s*', r'\1', t)
    t = re.sub(r'(?<=[صج])\s+(?=[\d٠-٩])', '', t)
    t = re.sub(r'\s+و\s*', ' و', t)
    return re.sub(r'\s+', ' ', t).strip(' :—-.')


def main(argv):
    show = '--list' in argv
    wider = []
    pages = 0
    refs = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'kings/*/index.html'))):
        slug = os.path.basename(os.path.dirname(path))
        data_path = os.path.join(ROOT, 'data/kings/%s.json' % slug)
        if not os.path.exists(data_path):
            continue
        data = json.load(open(data_path, encoding='utf-8'))
        known = {str(r.get('id')): r for r in data.get('references') or []}
        if not known:
            continue
        pages += 1
        page = open(path, encoding='utf-8', errors='replace').read()
        for anchor, body in LI.findall(page):
            rid = anchor[1:]
            if rid not in known:
                continue
            refs += 1
            page_cite = norm(NUM.sub('', norm(re.sub(r'<a\b.*?</a>', ' ', body, flags=re.S)))).strip()
            data_cite = norm(known[rid].get('citation') or '')
            if data_cite and page_cite.startswith(data_cite) and page_cite != data_cite:
                wider.append((slug, rid, page_cite[len(data_cite):]))
    for slug, rid, extra in wider:
        print('PAGE WIDER %-24s r%-3s the page adds: %s' % (slug, rid, extra[:120]))
    print('data_wider guard: %d page(s) checked, %d reference(s), %d where the page says more'
          % (pages, refs, len(wider)))
    return 1 if wider else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
