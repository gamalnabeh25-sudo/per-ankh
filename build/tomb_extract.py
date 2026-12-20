#!/usr/bin/env python3
"""Read a tomb page and write the record it is built from.

Seven of the ten tomb pages have no record: they are HTML somebody wrote. A page that
is not built from a record cannot be rebuilt, cannot be checked against its own text,
and carries whatever the last edit left in it. So the page itself is read into the
record shape, with nothing added: every paragraph is the page's paragraph, every source
is the page's source, and a paragraph that carries markup the shape cannot express is
kept verbatim rather than flattened.

    python3 build/tomb_extract.py sites/01-hdbh-algyzh/tombs/g7660-kaemsekhem/index.html

The one thing it does change: the word joiner the old citation builder put before every
superscript (231 of them across ten pages) is dropped, because it is invisible in the
source and renders as a zero-width character in the middle of the sentence.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WJ = '\u2060'
REF = re.compile(r'\u2060?<sup class="ref"><a href="#src-(\d+)">\d+</a></sup>')


def text_of(fragment):
    """The page's words, with a citation turned back into the marker it came from."""
    s = REF.sub(lambda m: '[%s]' % m.group(1), fragment)
    if '<' in s:
        return None                      # markup the shape cannot hold: keep it verbatim
    return html.unescape(s)


def blocks_of(inner):
    """A section body as a list of blocks: paragraphs, figures, anything else verbatim."""
    out = []
    pos = 0
    for m in re.finditer(r'<(p|figure)\b[^>]*>.*?</\1>', inner, re.S):
        if m.start() > pos:
            gap = inner[pos:m.start()].strip()
            if gap:
                out.append({'html': gap})
        chunk = m.group(0)
        cls = re.search(r'class="([^"]*)"', chunk[:120])
        if m.group(1) == 'p' and (not cls or cls.group(1) in ('', 'note', 'scrollhint')):
            body = re.search(r'<p[^>]*>(.*)</p>', chunk, re.S).group(1)
            t = text_of(body)
            if t is not None:
                out.append({'t': t} if not cls else {'t': t, 'cls': cls.group(1)})
                pos = m.end()
                continue
        out.append({'html': chunk.replace(WJ, '')})
        pos = m.end()
    tail = inner[pos:].strip()
    if tail:
        out.append({'html': tail.replace(WJ, '')})
    return out


def span_inner(fragment, cls):
    """The inside of the first <span class="cls">, to its own closing tag.

    A meta line can hold spans of its own (a page number isolated for direction), so a
    non-greedy match to the first </span> cuts the line and loses its words.
    """
    m = re.search(r'<span class="%s"[^>]*>' % cls, fragment)
    if not m:
        return ''
    depth = 1
    for t in re.finditer(r'<span\b|</span>', fragment[m.end():]):
        depth += 1 if t.group(0) == '<span' else -1
        if depth == 0:
            return fragment[m.end():m.end() + t.start()]
    return ''


def parse(page_path):
    s = open(page_path, encoding='utf-8').read()
    i = s.find('<div class="tomb-page">')
    j = s.find('</main>')
    body = s[i + len('<div class="tomb-page">'):j]
    # the tomb block ends at the last </div> before </main>
    body = body[:body.rfind('</div>')]

    def one(pattern, default=''):
        m = re.search(pattern, body, re.S)
        return html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else default

    badge_num = one(r'<span class="badge num">(.*?)</span>')
    badge = one(r'<span class="badge">(.*?)</span>')
    rec = {
        'schema': 'per-ankh/tomb-section/1',
        'title_ar': one(r'<h1>(.*?)</h1>'),
        'subtitle_ar': one(r'<p class="sub">(.*?)</p>'),
        'badge': badge,
        'badge_num': badge_num,
        'lead_ar': one(r'<p class="lead">(.*?)</p>'),
        'badgenote': one(r'<p class="badgenote">(.*?)</p>'),
        'facts': [{'k': html.unescape(re.sub(r'<[^>]+>', '', k)).strip(),
                   'v': html.unescape(re.sub(r'<[^>]+>', '', v)).strip()}
                  for k, v in re.findall(r'<span class="k">(.*?)</span><span class="v">(.*?)</span>', body, re.S)],
        'sections': [],
        'silences': [],
        'sources': [],
    }
    m = re.search(r'<span class="badge num">(.*?)</span>', body, re.S)
    if m:
        label = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
        parts = label.rsplit(' ', 2)
        if len(parts) >= 2 and re.match(r'^[A-Z]', parts[-1]):
            rec['site_label_ar'] = ' '.join(parts[:-2]) if len(parts) == 3 else parts[0]
            rec['tomb_number'] = ' '.join(parts[-2:])
    # The page is read as a sequence, not as a list of sections: a plan figure can sit
    # between two sections, and a reader that only collects <section> blocks drops it -
    # 152 words of a 1062-word page, which is how this was found.
    rec['body'] = []
    # the header, the lead and the facts are rebuilt from their own fields; the sequence
    # starts after them, or they would print twice
    def after_div(html_s, start):
        """The index just past the </div> that closes the div opening at `start`."""
        depth = 0
        for m in re.finditer(r'<div\b|</div>', html_s[start:]):
            depth += 1 if m.group(0) == '<div' else -1
            if depth == 0:
                return start + m.end()
        return start

    facts_at = body.find('<div class="facts">')
    pos = after_div(body, facts_at) if facts_at >= 0 else (re.search(r'</header>', body).end() if '</header>' in body else 0)
    for sm in re.finditer(r'<section id="([^"]+)">(.*?)</section>', body, re.S):
        gap = body[pos:sm.start()].strip()
        if gap:
            rec['body'].append({'html': gap.replace(WJ, '')})
        sid, inner = sm.group(1), sm.group(2)
        h2 = re.search(r'<h2>(.*?)</h2>', inner, re.S)
        rest = inner[h2.end():] if h2 else inner
        sec = {'id': sid,
               'title': html.unescape(re.sub(r'<[^>]+>', '', h2.group(1))).strip() if h2 else '',
               'blocks': blocks_of(rest)}
        rec['sections'].append(sec)
        rec['body'].append({'section': len(rec['sections']) - 1})
        pos = sm.end()
    tail = body[pos:]
    # the silences and sources blocks close the page; they are records of their own
    cut = tail.find('<div class="note"><h2>ما لا تقوله المصادر</h2>')
    if cut >= 0:
        tail = tail[:cut]
    if tail.strip():
        rec['body'].append({'html': tail.strip().replace(WJ, '')})
    sil = re.search(r'<h2>ما لا تقوله المصادر</h2>\s*<ul>(.*?)</ul>', body, re.S)
    if sil:
        rec['silences'] = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip()
                           for x in re.findall(r'<li>(.*?)</li>', sil.group(1), re.S)]
    for om in re.finditer(r'<h3>(مصادر [^<]*)</h3>\s*<ol class="srcs">(.*?)</ol>', body, re.S):
        lang = 'arabic' if 'عربية' in om.group(1) else 'foreign'
        for li in re.findall(r'<li id="src-(\d+)">(.*?)</li>', om.group(2), re.S):
            n, inner = li
            cit_html = span_inner(inner, 'cit')
            meta_html = span_inner(inner, 'meta')
            url = re.search(r'<a class="u"[^>]*href="([^"]+)"', inner)
            cit_txt = html.unescape(re.sub(r'<[^>]+>', ' ', cit_html)).strip() if cit_html else ''
            rec['sources'].append({'n': int(n), 'lang': lang, 'citation': re.sub(r'\s+', ' ', cit_txt),
                                   'cit_html': cit_html.strip(),
                                   'where': html.unescape(re.sub(r'<[^>]+>', '', meta_html)).strip(),
                                   'meta_html': meta_html.strip(),
                                   'url': url.group(1) if url else ''})
    return rec


if __name__ == '__main__':
    for p in sys.argv[1:]:
        rec = parse(p)
        slug = os.path.basename(os.path.dirname(p))
        out = os.path.join(ROOT, 'data', 'tombs', slug + '.json')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump(rec, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('%s -> %s | %d sections, %d sources, %d silences'
              % (slug, out, len(rec['sections']), len(rec['sources']), len(rec['silences'])))
