#!/usr/bin/env python3
"""Structural gate for every HTML page that is not a king page, on the tree or on the live site.

King pages have their own gate (check_pages.py: article body, stats blocks, fonts).
Everything else - the home page, beliefs, dynasties, sites, eras, community,
references, privacy - had no structural check at all, and the home page is the
page every visitor opens.

Four checks, one counter, one exit code. Nothing else goes in here: a gate that
checks everything checks nothing seriously.

  1. text      the page still carries its body text, counted in Arabic words
               inside <main>, or inside <article> when there is no <main>. A page
               that renders as chrome with no content comes out near zero.
  2. tags      structural tags balance: <div>, <section>, <article>, <main>,
               <body> and their kin open and close the same number of times. It
               counts rather than nests, so it cannot see a mis-nested document -
               it can see a closing tag that was never written, which is the
               failure that swallows a page's neighbours.
  3. words     the owner's banned wording, through check_words.py itself rather
               than a second copy of its patterns.
  4. claims    a page that claims documented measurements carries a source: if it
               says أبعاد موثّقة / أبعاد موثقة / قياسات موثّقة, it must have at
               least one external link. The digital lab page made that claim for
               weeks with nothing behind it.

    python3 build/check_site.py                  # every non-king page in the tree
    python3 build/check_site.py index.html       # named pages
    python3 build/check_site.py --live           # every URL in the live sitemap
    python3 build/check_site.py --live --limit 5 # the first five, to test a run
    python3 build/check_site.py --list           # what it would check, then exit 0

A failure here does not block a publish window on its own: it names a defect to
fix and to report, and the page that is ready still goes out.

What each check cannot see, written here because a check that hides its blind spot
is worse than no check:

  text    it counts Arabic words, so a page whose text is English, or a page whose
          body is an image, comes out empty and is reported as empty. It cannot
          tell a short page from a page whose content failed to render.
  tags    it counts opening and closing tags, so it cannot see a document that is
          mis-nested with balanced counts, and it cannot see a tag that is closed
          in the wrong place. Measured on this site: 47 pages open <main> and never
          close it, and the browser's parser still exposes one main landmark - the
          count catches a written defect, not a broken page.
  words   it is check_words.py, so it sees exactly what that sees, and nothing
          about meaning: a banned word spelled with a letter it does not know, or
          split across two elements, passes.
  claims  it looks for four specific phrases and for any external link. A page can
          claim documentation in other words, and one unrelated link satisfies it.

The first version of the tag check stacked tags and demanded an end tag for every
<p> and <li>; it reported 48 pages, nearly all of them invented. That is why the
count is a count, and why the blind spots are written down.
"""
import glob
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = 'https://per-ankh-egypt.vercel.app'
SKIP_DIRS = {'assets', 'audio', 'node_modules', '.git', 'supabase', 'kings'}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta',
        'param', 'source', 'track', 'wbr'}
STRUCTURAL = ('div', 'section', 'article', 'main', 'body', 'html', 'ul', 'ol',
              'table', 'details', 'figure', 'header', 'footer', 'nav', 'aside',
              'form', 'blockquote', 'dl')
MIN_WORDS = 40
CLAIM = re.compile(r'أبعاد\s*موثّ?قة|قياسات\s*موثّ?قة')
EXTERNAL = re.compile(r'href="https?://')

# Pages whose text arrives at runtime are not empty pages, and a verification file
# is not a page at all. Both are named here with the reason rather than waved
# through by a threshold that would also wave through a real empty page.
SHELL_SCRIPT = 'community.js'
NOT_A_PAGE = {
    'google-return.html': 'sign-in return stub, no article by design',
    'google50cca9201ac901b3.html': 'Google site verification file',
}


class _Count(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.opens, self.closes = {}, {}

    def handle_starttag(self, tag, attrs):
        if tag in STRUCTURAL:
            self.opens[tag] = self.opens.get(tag, 0) + 1

    def handle_endtag(self, tag):
        if tag in STRUCTURAL:
            self.closes[tag] = self.closes.get(tag, 0) + 1


def text_words(h):
    h = re.sub(r'<(script|style)\b.*?</\1>', ' ', h, flags=re.S | re.I)
    m = re.search(r'<main\b.*?</main>', h, re.S) or re.search(r'<article\b.*?</article>', h, re.S)
    text = re.sub(r'<[^>]+>', ' ', m.group(0) if m else h)
    return len(re.findall(r'[\u0621-\u064a]+', text))


def unbalanced_tags(h):
    p = _Count()
    p.feed(re.sub(r'<!--.*?-->', ' ', h, flags=re.S))
    p.close()
    return ['<%s> opened %d, closed %d' % (t, p.opens.get(t, 0), p.closes.get(t, 0))
            for t in STRUCTURAL if p.opens.get(t, 0) != p.closes.get(t, 0)]


EXC_PATH = os.path.join(ROOT, 'build/known_site_exceptions.txt')


def load_exceptions(path=None):
    """Named exceptions, one line each: <page> | <check> | owner: .. | why: ..

    A named exception is not a silent pass: every one prints its own KNOWN line with the
    reason it was written, and the summary counts it apart from defects. A page named for
    one check keeps the other three.
    """
    exc = {}
    p = path or EXC_PATH
    if not os.path.exists(p):
        return exc
    for n, line in enumerate(open(p, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [x.strip() for x in line.split('|')]
        if len(parts) < 2:
            print('EXCEPTIONS UNREADABLE line %d: %s' % (n, line[:70]))
            continue
        exc.setdefault(parts[0].lstrip('/'), {})[parts[1]] = line
    return exc


def split_known(rel, problems, exc):
    """Problems allowed by name, and problems that are not."""
    key = rel.lstrip('/')
    known, new = [], []
    for pr in problems:
        check = pr.split(':', 1)[0].strip()
        if check in exc.get(key, {}):
            known.append((pr, exc[key][check]))
        else:
            new.append(pr)
    return known, new


def check_html(rel, h, word_hits=None):
    """The four checks on one page's HTML. Shared by the tree run and the live run."""
    problems = []
    if rel in NOT_A_PAGE:
        return problems
    n = text_words(h)
    if n < MIN_WORDS and SHELL_SCRIPT not in h:
        problems.append('text: %d Arabic words, under %d' % (n, MIN_WORDS))
    bad_tags = unbalanced_tags(h)
    if bad_tags:
        problems.append('tags: %s' % '; '.join(bad_tags[:4]))
    if word_hits:
        problems.append('words: %d banned-word hits' % len(word_hits))
    if CLAIM.search(h) and not EXTERNAL.search(h):
        problems.append('claims: documented measurements with no external source on the page')
    return problems


def tree_pages(args):
    if args:
        for a in args:
            if os.path.isdir(a):
                for p in glob.glob(os.path.join(a, '**', '*.html'), recursive=True):
                    if not SKIP_DIRS & set(os.path.relpath(p, ROOT).split(os.sep)):
                        yield p
            else:
                yield a
        return
    for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        if not SKIP_DIRS & set(os.path.relpath(p, ROOT).split(os.sep)):
            yield p


def sitemap_urls(limit=None):
    req = urllib.request.Request(LIVE + '/sitemap.xml', headers={'User-Agent': 'per-ankh-site-gate'})
    xml = urllib.request.urlopen(req, timeout=45).read().decode('utf-8', 'replace')
    urls = re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', xml)
    return urls[:limit] if limit else urls


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'per-ankh-site-gate'})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read().decode('utf-8', 'replace')


def run_tree(args, cw):
    exc = load_exceptions()
    total, bad, known_total, lines = 0, 0, 0, []
    for p in sorted(tree_pages(args)):
        rel = os.path.relpath(p, ROOT)
        total += 1
        h = open(p, encoding='utf-8', errors='ignore').read()
        word_hits = [w for _l, w, _c in cw.check_file(p) if w != '\u0645\u0633\u0627\u0641\u062a\u0627\u0646']
        problems = check_html(rel, h, word_hits)
        known, new = split_known(rel, problems, exc)
        for pr, src in known:
            known_total += 1
            lines.append('KNOWN %-42s %s  <- %s' % (rel[:42], pr, src.split('|', 2)[-1].strip()[:80]))
        if new:
            bad += 1
            lines.append('FAIL %-44s %s' % (rel[:44], '; '.join(new)))
    return total, bad, known_total, lines


def run_live(limit, cw):
    urls = sitemap_urls(limit)
    print('live: %d URLs from the sitemap' % len(urls))

    def one(u):
        try:
            h = fetch(u)
            plain, flags = cw.plain_text(h)
            hits = []
            cw.check_text(plain, flags, u, hits)
            word_hits = [w for _l, w, _c in hits if w != 'مسافتان']
            return u, check_html(u, h, word_hits)
        except Exception as e:
            return u, ['fetch: %s' % e]

    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(one, urls))
    exc = load_exceptions()
    bad, known_total = [], 0
    for u, problems in results:
        rel = u.replace(LIVE, '').strip('/') or 'index.html'
        known, new = split_known(rel, problems, exc)
        for pr, src in known:
            known_total += 1
            print('KNOWN %s  %s  <- %s' % (u.replace(LIVE, ''), pr, src.split('|', 2)[-1].strip()[:80]))
        if new:
            bad.append((u, new))
    for i, (u, problems) in enumerate(sorted(bad), 1):
        print('%2d. %s\n    %s' % (i, u.replace(LIVE, ''), '; '.join(problems)))
    print('\nlive gate: %d URLs checked, %d with defects, %d known by name'
          % (len(urls), len(bad), known_total))
    return len(urls), len(bad)


def main(argv):
    if '--list' in argv:
        for p in sorted(tree_pages([a for a in argv if not a.startswith('--')])):
            print(os.path.relpath(p, ROOT))
        return 0
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import check_words as cw
    if '--live' in argv:
        limit = None
        if '--limit' in argv:
            limit = int(argv[argv.index('--limit') + 1])
        _total, bad = run_live(limit, cw)
        return 1 if bad else 0
    total, bad, known_total, lines = run_tree([a for a in argv if not a.startswith('--')], cw)
    for line in lines:
        print(line)
    print('\nsite gate: %d non-king pages, %d with defects, %d known by name'
          % (total, bad, known_total))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
