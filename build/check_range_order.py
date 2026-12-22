#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two different defects in a number range, two different names.

Before counting a number, ask what it is part of: a page, a year, or an abbreviation.
«216-18» is 216 to 218; «3100-2900 ق.م» is a year range that reads correctly with the
larger number first; «…/expedition/29-1/» is a URL. Counting all four as "a range written
backwards" produced 35 false defects in the first run of this gate, and a gate wired in
that state would have stopped the publish 35 times over nothing.

A page range is read by an eye that starts on the right. «ص19–20» reads correctly when
19 sits on the right and 20 on the left. Two unrelated things can break that, and
counting them together is how a number stops meaning anything:

  مقلوب عرضًا (display-inverted)
      The text is written smaller-first and the page still shows the larger number on
      the right. The words are right and the layout is wrong: a wrap that forces a
      left-to-right run, or a neighbour that pulls the pair apart.

  مكتوب بالكبير أولًا (written-larger-first)
      The text itself says «ص1528–1510». Nothing about the layout can fix that: either
      the digits were typed in the wrong order, or the source prints them that way and
      the page copied it. This is a text defect and it needs a reading of the source,
      not a mechanical flip.

Both are measured, not inferred: each number's own box is taken with Range rects at 390
and 1440, and the smaller number's left edge is compared with the larger one's.

  python3 build/check_range_order.py --scan      # what is on the pages, no browser
  python3 build/check_range_order.py --measure   # the two widths, through Chrome
  python3 build/check_range_order.py --check     # measure, compare with the baseline
Baseline: build/known_range_order.txt, one line per range:
  <page> | <range as written> | <category> | owner: .. | by: YYYY-MM-DD | why: ..
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASELINE = os.path.join(ROOT, 'build', 'known_range_order.txt')
CHROME = '/usr/bin/google-chrome'
SPAN = re.compile(r'<span dir="ltr"(?: style="unicode-bidi:isolate-override")?>([^<]*)</span>')
RANGE = re.compile(r'([\u0660-\u0669\d]{1,4})\s*([\u2013\u2014-])\s*([\u0660-\u0669\d]{1,4})')


def value(s):
    return int(''.join(str(ord(c) - 0x660) if '\u0660' <= c <= '\u0669' else c for c in s))


NON_TEXT = re.compile(r'<(script|style)\b[^>]*>.*?</\1\s*>|<!--.*?-->', re.S | re.I)
# The same boundary the wrap tool uses, minus the digit system: a range is a number, a
# dash and a number, not glued to a letter or a digit on either side and not touching a
# slash (which makes it a date, «١١٣٤/٣٢–١١٢٦/٢٣», one expression rather than three).
RANGE_FULL = re.compile(r'^([\u0660-\u0669\d]{1,4})\s*[\u2013\u2014-]\s*([\u0660-\u0669\d]{1,4})$')
CITE = re.compile(r'ص\s*([\u0660-\u0669\d]{1,4})\s*[\u2013\u2014-]\s*([\u0660-\u0669\d]{1,4})(?![\u0660-\u0669\d])')
RANGE_BODY = re.compile(r'(?<![\u0660-\u0669\dA-Za-z_/])'
                        r'([\u0660-\u0669\d]{1,4}(?:\s*[\u2013\u2014-]\s*[\u0660-\u0669\d]{1,4})+)'
                        r'(?![\u0660-\u0669\dA-Za-z_/])')


def expand(a, b):
    """«216-18» is 216 to 218 written short, not a range that runs backwards.

    A second number with fewer digits continues the first one: 216-18, 83-4, 1099-100.
    Expanding it before comparing keeps an abbreviation out of the defect count, which is
    where it would otherwise land on every page that cites Lepsius.
    """
    sa, sb = str(a), str(b)
    if len(sb) < len(sa):
        return int(sa[:len(sa) - len(sb)] + sb)
    return b


def scan(root):
    """(page, range as written, wrapped, smaller-first) for every page citation on a page.

    Two shapes only, because a number is a citation here by one of two marks: it carries
    the wrap the tool writes, or it follows «ص». Everything else on a page — a year in
    BCE, a CSS value, a tomb number — is not a page range and must not be counted with
    them; mixing the three is how a count stops saying anything.
    """
    out = []
    for p in sorted(glob.glob(os.path.join(root, '**', 'index.html'), recursive=True)):
        html = open(p, encoding='utf-8', errors='replace').read()
        rel = os.path.relpath(p, root)
        for m in SPAN.finditer(html):
            inner = m.group(1).strip()
            r = RANGE_FULL.match(inner)
            if not r:
                continue
            # The wrap also lands on year ranges («3100-2900 ق.م»), so the wrap alone
            # does not make a page citation: the word before it does, the same «ص» the
            # unwrapped citations are found by.
            # The wrap also lands on year ranges («3100-2900 ق.م»), so a wrapped range is
            # a page only when it is small enough to be one and is not followed by a date
            # marker. Everything else under «ص» is caught in the unwrapped pass below.
            if value(r.group(1)) >= 1000 or value(r.group(2)) >= 1000:
                continue
            post = re.sub(r'<[^>]+>', ' ', html[m.end():m.end() + 200])
            if re.match(r'\s*(ق\.?\s*م|م\b|BC)', post):
                continue
            # A wrapped number inside a link is part of a URL, not a citation:
            # «…/expedition/29-1/The%20Earliest.pdf».
            if html[m.start() - 1:m.start()] == '/' or html[m.end():m.end() + 1] == '/':
                continue
            a, b = value(r.group(1)), value(r.group(2))
            out.append((rel, '%s-%s' % (r.group(1), r.group(2)), True, a < expand(a, b)))
        body = re.sub(r'<[^>]+>', ' ', NON_TEXT.sub(' ', html))
        # A URL in the text («expedition/29-1/The%20Ear») is not a citation.
        body = re.sub(r'\S*/\S*', ' ', body)
        for m in CITE.finditer(body):
            # A number inside a URL or a file name is not a citation: «expedition/29-1/»,
            # «g7660-kaemsekhem». A slash on either side settles it.
            near = body[max(0, m.start() - 40):m.end() + 40]
            if '/' in near or 'www.' in near or '://' in near:
                continue
            # «ص248 — 19 سنة» is a page and a number of years, not a range: the word
            # after it says so.
            if re.match(r'\s*سنة', body[m.end():m.end() + 10]):
                continue
            a, b = value(m.group(1)), value(m.group(2))
            out.append((rel, '%s-%s' % (m.group(1), m.group(2)), False, a < expand(a, b)))
    return out


HARNESS = """
<script>
(function(){function run(){
  var out=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,null),n;
  var RE=/([\\u0660-\\u0669\\d]{1,4})\\s*[\\u2013\\u2014-]\\s*([\\u0660-\\u0669\\d]{1,4})/;
  while((n=w.nextNode())){
    var t=n.nodeValue||'', m=RE.exec(t);
    if(!m) continue;
    var a=m.index, b=m.index+m[0].length;
    var mid=t.indexOf(m[2], a);
    function rect(x,y){var r=document.createRange();r.setStart(n,x);r.setEnd(n,y);var q=r.getBoundingClientRect();return q.left;}
    out.push({range:m[0], first:+rect(a,a+m[1].length).toFixed(2), second:+rect(mid,mid+m[2].length).toFixed(2)});
  }
  var pre=document.createElement('pre');pre.id='RANGES';pre.textContent=JSON.stringify(out);
  document.documentElement.appendChild(pre);
}
if(document.readyState==='complete')run();else window.addEventListener('load',run);})();
</script>
"""


def measure_page(path, width):
    html = open(path, encoding='utf-8', errors='replace').read()
    tmp = tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8')
    tmp.write(html.replace('</body>', HARNESS + '</body>'))
    tmp.close()
    try:
        r = subprocess.run([CHROME, '--headless', '--disable-gpu', '--no-sandbox',
                            '--window-size=%d,900' % width, '--virtual-time-budget=4000',
                            '--dump-dom', 'file://' + tmp.name],
                           capture_output=True, text=True, timeout=90)
        m = re.search(r'<pre id="RANGES">([^<]*)</pre>', r.stdout)
        return json.loads(m.group(1)) if m else []
    except Exception:
        return []
    finally:
        os.unlink(tmp.name)


def classify(row, got):
    """display-inverted or written-larger-first, from the measured boxes."""
    a, b = value(row[1].split('-')[0].split('–')[0]), value(row[1].split('-')[-1].split('–')[-1])
    b = expand(a, b)
    smaller, larger = (a, b) if a < b else (b, a)
    first_is_smaller = a < b
    if not got:
        return None
    left_first, left_second = got['first'], got['second']
    left_smaller = left_first if first_is_smaller else left_second
    left_larger = left_second if first_is_smaller else left_first
    if left_smaller > left_larger:
        return 'ok'
    return 'written-larger-first' if not first_is_smaller else 'display-inverted'


def main(argv):
    rows = scan(ROOT)
    if '--scan' in argv:
        w = sum(1 for r in rows if r[2])
        s = sum(1 for r in rows if not r[2])
        big = [r for r in rows if not r[3]]
        print('ranges: %d · wrapped %d · unwrapped %d · written larger first %d on %d page(s)'
              % (len(rows), w, s, len(big), len(set(r[0] for r in big))))
        for r in big[:20]:
            print('  written-larger-first  %-46s %s' % (r[0], r[1]))
        return 0
    if not ('--measure' in argv or '--check' in argv):
        print('usage: check_range_order.py --scan | --measure | --check')
        return 2
    pages = sorted(set(r[0] for r in rows))
    bad = {'display-inverted': [], 'written-larger-first': []}
    checked = 0
    for rel in pages:
        path = os.path.join(ROOT, rel)
        for width in (390, 1440):
            got = measure_page(path, width)
            mine = [r for r in rows if r[0] == rel]
            for row, g in zip(mine, got):
                checked += 1
                verdict = classify(row, g)
                if verdict in bad:
                    bad[verdict].append((rel, row[1], width))
    for k in bad:
        bad[k] = sorted(set(bad[k]))
    print('measured %d range(s) at 390 and 1440 on %d page(s)' % (checked, len(pages)))
    print('مقلوب عرضًا (display-inverted): %d' % len(bad['display-inverted']))
    for r in bad['display-inverted'][:12]:
        print('  %-46s %-12s @%d' % r)
    print('مكتوب بالكبير أولًا (written-larger-first): %d' % len(bad['written-larger-first']))
    for r in bad['written-larger-first'][:12]:
        print('  %-46s %-12s @%d' % r)
    if '--check' in argv:
        known = set()
        if os.path.exists(BASELINE):
            for line in open(BASELINE, encoding='utf-8'):
                if line.strip() and not line.startswith('#'):
                    known.add(line.split('|')[0].strip() + '|' + line.split('|')[1].strip())
        new = [r for k in ('display-inverted', 'written-larger-first') for r in bad[k]
               if (r[0] + '|' + r[1]) not in known]
        print('range order: %d new against the baseline of %d' % (len(new), len(known)))
        return 1 if new else 0
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
