#!/usr/bin/env python3
"""One section header for /sites/ and /daily-life/: the king pages' pa-sec-head.

The king pages have had one header since 22 Dec: <summary class="pa-sec-head"> with the
banner picture as the card, and <summary class="pa-sec-head nob"> where a section has no
picture. Two families were left on the systems that came before it:

  /sites/*/index.html    17 pages, 144 sections: class="hb" on the picture sections,
                         no class at all on the rest, <img class="bnr"> straight in the
                         summary with the number chip and the chevron beside it.
  /daily-life/index.html 21 sections: class="nob" on the 17 with no picture, a bare
                         <summary> on the 4 with one.

What this writes, per section:

  <summary class="pa-sec-head"><picture><img …></picture><span class="pa-sec-n">١</span>
  <span class="pa-sec-t">العنوان</span><span class="pa-sec-ch"><svg …/></span></summary>

and <summary class="pa-sec-head pa-nob"> for a section with no picture. pa-nob, not nob:
/daily-life/ already used nob for another meaning (21 summaries, 17 of them imageless), so
putting the king-page meaning on that class would have repainted the page it was meant to
fix. The rules live in assets/fonts.css next to the banner rules.

The page's own header rules go with the markup: every selector carrying .hb or .bnr is
dropped, and .acc>summary:not(.hb) — the "no picture" bar that only worked because hb was
still there — becomes .acc>summary.pa-nob. Nothing else in the page's CSS is touched.

  python3 build/unify_headers.py --check    # counts on this tree, exit 1 on a violation
  python3 build/unify_headers.py --apply    # rewrite the 18 pages (idempotent)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, 'sites', '*', 'index.html')
DAILY = os.path.join(ROOT, 'daily-life', 'index.html')

# The chevron the king pages draw inside .pa-sec-ch. Only written where the span is empty;
# a page that already carries one keeps its own.
CHEV = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>')

VOID = {'img', 'source', 'br', 'input', 'meta', 'link', 'hr', 'area', 'col', 'embed',
        'param', 'track', 'wbr'}
RENAME = {'n': 'pa-sec-n', 't': 'pa-sec-t', 'ch': 'pa-sec-ch'}

SUMMARY = re.compile(r'(<details class="acc[^"]*"[^>]*>\s*)(<summary[^>]*>)(.*?)(</summary>)', re.S)
RULE = re.compile(r'([^{}]+)\{([^{}]*)\}')
STYLE = re.compile(r'(<style[^>]*>)(.*?)(</style>)', re.S)


def pages():
    return sorted(glob.glob(PAGES)) + [DAILY]


# ---------------------------------------------------------------- markup

def set_class(tag, want):
    """Set the class attribute of an opening tag, dropping hb/nob, keeping the rest."""
    m = re.search(r'class="([^"]*)"', tag)
    old = m.group(1).split() if m else []
    keep = [c for c in old if c not in ('hb', 'nob', 'pa-sec-head', 'pa-nob', 'pa-cap')]
    cls = ['pa-sec-head'] + ([want] if want else []) + keep
    new = 'class="%s"' % ' '.join(cls)
    if m:
        return tag[:m.start()] + new + tag[m.end():]
    return re.sub(r'^(<\w+)', r'\1 ' + new, tag)


def strip_bnr(tag):
    return re.sub(r'\sclass="([^"]*)"',
                  lambda m: ' class="%s"' % ' '.join(c for c in m.group(1).split() if c != 'bnr')
                  if ' '.join(c for c in m.group(1).split() if c != 'bnr') else '', tag)


def walk(inner):
    """Yield (depth, tag) for each opening tag in a summary's inner HTML."""
    depth = 0
    for tok in re.finditer(r'<[^>]+>|[^<]+', inner):
        t = tok.group(0)
        if t.startswith('</'):
            depth -= 1
        elif t.startswith('<'):
            name = re.match(r'<([a-zA-Z0-9]+)', t)
            yield depth, t, tok.start(), tok.end()
            if name and name.group(1).lower() not in VOID and not t.endswith('/>'):
                depth += 1


def rewrite_summary(inner):
    """The section header of one <summary>, in the king-page system."""
    has_pic = '<picture' in inner or '<img' in inner
    spans = list(walk(inner))
    edits = []           # (start, end, text)
    bdg = None
    for depth, tag, s, e in spans:
        if tag.startswith('<img'):
            edits.append((s, e, strip_bnr(tag)))
            continue
        if depth != 0:
            continue
        m = re.match(r'<span([^>]*)>', tag)
        if not m:
            continue
        cm = re.search(r'class="([^"]*)"', tag)
        if not cm:
            continue
        cls = cm.group(1).split()
        if len(cls) == 1 and cls[0] in RENAME:
            edits.append((s, e, tag.replace('class="%s"' % cm.group(1),
                                            'class="%s"' % RENAME[cls[0]])))
        elif 'bdg' in ' '.join(cls):
            bdg = (s, e)
    out = inner
    for s, e, t in reversed(edits):
        out = out[:s] + t + out[e:]
    # A «موثّق» chip sitting beside the title rather than inside it belongs with the title,
    # as it already does on the other 45 sections. Left where it was it would be the one
    # thing still drawn on a banner whose number, title and chevron the system hides.
    if bdg:
        out = move_chip_into_title(out)
    # <img> straight in the summary becomes the picture the banner rules expect
    if not '<picture' in out:
        m = re.match(r'\s*(<img[^>]*>)', out)
        if m:
            out = '<picture>' + m.group(1) + '</picture>' + out[m.end():]
    # the chevron: the king pages draw one, these pages left the span empty
    out = re.sub(r'(<span class="pa-sec-ch">)\s*(</span>)',
                 lambda m: m.group(1) + CHEV + m.group(2), out)
    return out, has_pic


def element_end(s, start):
    """End offset of the element whose opening tag starts at start."""
    depth = 0
    for tok in re.finditer(r'<[^>]+>|[^<]+', s[start:]):
        t = tok.group(0)
        if t.startswith('</'):
            depth -= 1
            if depth == 0:
                return start + tok.end()
        elif t.startswith('<'):
            name = re.match(r'<([a-zA-Z0-9]+)', t)
            if name and name.group(1).lower() not in VOID and not t.endswith('/>'):
                depth += 1
    return len(s)


def move_chip_into_title(inner):
    chips = [(d, s, e) for d, t, s, e in walk(inner)
             if d == 0 and re.match(r'<span[^>]*class="[^"]*\bbdg\b', t)]
    title = [s for d, t, s, e in walk(inner) if d == 0 and 'class="pa-sec-t"' in t]
    if len(chips) != 1 or len(title) != 1:
        return inner
    cs, ce = chips[0][1], element_end(inner, chips[0][1])
    chip = inner[cs:ce]
    rest = inner[:cs] + inner[ce:]
    ts = rest.index('class="pa-sec-t"')
    ts = rest.rindex('<span', 0, ts)
    te = element_end(rest, ts)
    close = rest.rindex('</span>', ts, te)
    return rest[:close] + chip + rest[close:]


def convert_page(text):
    def one(m):
        head, sm, inner, close = m.groups()
        new_inner, has_pic = rewrite_summary(inner)
        return head + set_class(sm, 'pa-cap' if has_pic else 'pa-nob') + new_inner + close
    return SUMMARY.sub(one, text)


# ---------------------------------------------------------------- css

def convert_css(text):
    def one(m):
        open_, body, close = m.groups()

        def rule(rm):
            sel, decl = rm.group(1), rm.group(2)
            if '@' in sel:
                return rm.group(0)
            sels = [s.strip() for s in sel.split(',')]
            sels = [s.replace(':not(.hb)', '.pa-nob') for s in sels]
            sels = [s for s in sels if not re.search(r'\.hb\b|\.bnr\b', s)]
            if not sels:
                return ''
            return ','.join(sels) + '{' + decl + '}'

        return open_ + RULE.sub(rule, body) + close
    return STYLE.sub(one, text)


# ---------------------------------------------------------------- check

def measure():
    rows = []
    for p in pages():
        raw = open(p, encoding='utf-8', errors='replace').read()
        rel = os.path.relpath(p, ROOT)
        heads = []
        for m in SUMMARY.finditer(raw):
            inner = m.group(3)
            cls = re.search(r'class="([^"]*)"', m.group(2))
            cls = cls.group(1).split() if cls else []
            heads.append({'pic': '<img' in inner, 'cls': cls})
        rows.append({
            'page': rel,
            'sections': len(heads),
            'pa-sec-head': sum(1 for h in heads if 'pa-sec-head' in h['cls']),
            'pa-nob': sum(1 for h in heads if 'pa-nob' in h['cls']),
            'pa-cap': sum(1 for h in heads if 'pa-cap' in h['cls']),
            'no_pic': sum(1 for h in heads if not h['pic']),
            'pic': sum(1 for h in heads if h['pic']),
            'hb': len(re.findall(r'\.hb\b|\bclass="[^"]*\bhb\b', raw)),
            'bnr': len(re.findall(r'\.bnr\b|\bclass="[^"]*\bbnr\b', raw)),
            'plain_head': sum(1 for h in heads if 'pa-sec-head' not in h['cls']),
        })
    return rows


def check(quiet=False):
    rows = measure()
    bad = []
    for r in rows:
        if r['pa-sec-head'] != r['sections']:
            bad.append('%s: %d sections, %d pa-sec-head' % (r['page'], r['sections'], r['pa-sec-head']))
        if r['pa-nob'] != r['no_pic']:
            bad.append('%s: %d without a picture, %d pa-nob' % (r['page'], r['no_pic'], r['pa-nob']))
        if r['pa-cap'] != r['pic']:
            bad.append('%s: %d with a picture, %d pa-cap' % (r['page'], r['pic'], r['pa-cap']))
        if r['hb']:
            bad.append('%s: hb %d' % (r['page'], r['hb']))
        if r['bnr']:
            bad.append('%s: bnr %d' % (r['page'], r['bnr']))
    tot = {k: sum(r[k] for r in rows) for k in ('sections', 'pa-sec-head', 'pa-nob', 'pa-cap', 'no_pic', 'pic')}
    print('header system: %d pages · %d sections · %d pa-sec-head · %d pa-nob '
          '(%d sections without a picture) · %d pa-cap (%d with a picture) · hb %d · bnr %d'
          % (len(rows), tot['sections'], tot['pa-sec-head'], tot['pa-nob'], tot['no_pic'],
             tot['pa-cap'], tot['pic'], sum(r['hb'] for r in rows), sum(r['bnr'] for r in rows)))
    if not quiet:
        for r in rows:
            print('  %-32s %3d sections · %3d pa-sec-head · %2d pa-nob (%2d no picture) · %2d pa-cap · hb %d · bnr %d'
                  % (r['page'], r['sections'], r['pa-sec-head'], r['pa-nob'], r['no_pic'],
                     r['pa-cap'], r['hb'], r['bnr']))
    for b in bad:
        print('  FAIL ' + b)
    return 1 if bad else 0


def apply():
    for p in pages():
        raw = open(p, encoding='utf-8').read()
        new = convert_css(convert_page(raw))
        if new != raw:
            open(p, 'w', encoding='utf-8').write(new)
            print('wrote ' + os.path.relpath(p, ROOT))
        else:
            print('unchanged ' + os.path.relpath(p, ROOT))


def main():
    args = sys.argv[1:]
    if '--apply' in args:
        apply()
    if '--check' in args or '--apply' not in args:
        return check(quiet='--quiet' in args)
    return 0


if __name__ == '__main__':
    sys.exit(main())
