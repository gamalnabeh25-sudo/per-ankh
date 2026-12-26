#!/usr/bin/env python3
"""Refuse a page whose <head> is not a head.

On 2026-12-13 an image pass (6836177) wrote its <source> tags at a relative
offset used as an absolute one, so the tag landed ~400 characters early, inside
the meta description and the canonical link. 295 pages shipped; 78 of them kept
a broken head past the first repair, and those pages were live for over twenty
minutes: the meta description was cut mid-word and the browser printed the rest
of the tag -- decoding="async" width="600" -- as visible text on the page.

No gate looked at the head, so every gate passed. This one looks at the head and
nothing else.

Hard failures (the build stops):
  * a <source>, <img> or <picture> before </head>  (an image belongs to the body)
  * a tag inside the head with an odd number of quotes  (a truncated attribute)
  * display text loose in the head, outside any tag
  * a canonical link whose href is not an absolute https URL on this site's host

Warnings (reported, do not stop the build):
  * a page with no canonical link at all, or with more than one

  python3 build/check_head_integrity.py [--self-test] [paths...]
"""
import glob, os, re, sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'per-ankh-egypt.vercel.app'

TAG = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9-]*)([^>]*)>')
# Matched against the raw head, not the parsed tags: the whole point of the
# 2026-12-13 defect is that the tag was never parsed as a tag. It sat inside an
# open attribute, so a parser sees one malformed <link> and no <source> at all.
RAW_BODY_TAG = re.compile(r'<\s*(source|img|picture)\b', re.I)
CANON = re.compile(r'<link\b[^>]*\brel="canonical"[^>]*>', re.I)


def head_of(html):
    i = html.find('</head>')
    return html[:i] if i >= 0 else None


def check_html(html):
    """(failures, warnings) for one page's head."""
    fails, warns = [], []
    # The document has to start as a document. On 2026-12-13 the homepage opened
    # with «<!DOCTYP<script …></script>E html>» -- a script tag written inside the
    # doctype -- and the browser printed «E html>» above the header for readers.
    if not re.match(r'\s*<!doctype html>', html[:400], re.I):
        fails.append(('no clean doctype', ' '.join(html[:70].split())))
    head = head_of(html)
    if head is None:
        return [('no head close', 'page has no </head>')], warns

    for m in RAW_BODY_TAG.finditer(head):
        fails.append(('image tag in head', '<%s> at offset %d' % (m.group(1).lower(), m.start())))
    if fails:                       # one report per page is enough for the same defect
        fails = fails[:1]

    for m in TAG.finditer(head):
        name, attrs = m.group(2).lower(), m.group(3)
        if name in ('source', 'img', 'picture'):
            continue                # already reported by the raw scan
        if attrs.count('"') % 2:
            fails.append(('truncated attribute', '<%s%s> at offset %d' % (name, attrs[:70], m.start())))

    # Loose text in the head: drop the elements whose content is legitimately
    # text (title, style, script), then comments and doctype, then every tag.
    # Anything left is a fragment of a broken tag that the browser prints.
    stripped = re.sub(r'<(title|style|script)\b[^>]*>.*?</\1\s*>', '', head, flags=re.S | re.I)
    stripped = TAG.sub('', re.sub(r'<!--.*?-->', '', stripped, flags=re.S))
    stripped = re.sub(r'<!doctype[^>]*>', '', stripped, flags=re.I)
    if stripped.strip():
        fails.append(('text in head', ' '.join(stripped.split())[:90]))

    canons = CANON.findall(head)
    if not canons:
        warns.append(('canonical missing', 'no link rel=canonical in the head'))
    elif len(canons) > 1:
        warns.append(('canonical duplicated', '%d canonical links' % len(canons)))
    for c in canons:
        h = re.search(r'href="([^"]*)"', c)
        if not h:
            fails.append(('canonical unclosed', c[:90]))
        elif not h.group(1).startswith('https://%s/' % HOST):
            fails.append(('canonical host', h.group(1)[:90]))
        # A canonical that names the file and not the page gives a crawler two addresses
        # for one page: /kings/019-khwfw/index.html and /kings/019-khwfw/ both answer 200
        # and each claims to be the canonical. 165 pages shipped that way and this gate
        # was green, because it checked the host and never the shape of the path.
        elif h.group(1).endswith('/index.html'):
            fails.append(('canonical names the file', h.group(1)[:90]))
    return fails, warns


def scan(paths):
    broken, warned, seen = [], [], 0
    for p in paths:
        try:
            html = open(p, encoding='utf-8', errors='replace').read()
        except OSError as e:
            broken.append((p, [('unreadable', str(e))]))
            continue
        seen += 1
        fails, warns = check_html(html)
        if fails:
            broken.append((p, fails))
        if warns:
            warned.append((p, warns))
    return seen, broken, warned


def self_test():
    """Six heads: one clean, five broken in the ways the incident produced."""
    ok = True
    clean = ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
             '<title>آتوم — بر عنخ</title><meta name="description" content="معبود عين شمس الأول.">'
             '<link rel="canonical" href="https://%s/beliefs/atum/">'
             '<meta name="robots" content="index,follow">'
             '<style>body{color:#fff}</style>'
             '<link rel="stylesheet" href="/assets/fonts.css"></head><body><p>نص</p></body></html>' % HOST)
    cases = [
        ('clean head', clean, 0, 0),
        ('source tag in head', clean.replace('<meta name="robots"',
         '<source type="image/webp" srcset="a.webp 400w"><meta name="robots"'), 1, 0),
        # the real signature: the canonical cut in half and a source tag written over it
        ('canonical cut by a source tag',
         clean.replace('<link rel="canonical" href="https://%s/beliefs/atum/">' % HOST,
                       '<link rel="can<source type="image/webp" srcset="a.webp 400w">'), 1, 0),
        ('canonical on another host',
         clean.replace('https://%s/beliefs/atum/' % HOST, 'https://example.com/beliefs/atum/'), 1, 0),
        ('text loose in the head',
         clean.replace('</head>', 'srcset="a.webp 400w" decoding="async"></head>'), 1, 0),
        ('no canonical at all (warning only)',
         re.sub(r'<link rel="canonical"[^>]*>', '', clean), 0, 1),
    ]
    for name, html, want_f, want_w in cases:
        f, w = check_html(html)
        got = (len(f), len(w))
        good = got == (want_f, want_w)
        print('%-4s %-38s %d fail / %d warn (wanted %d / %d)'
              % ('PASS' if good else 'FAIL', name, got[0], got[1], want_f, want_w))
        ok = ok and good
    return 0 if ok else 1


def load_baseline(argv):
    """Paths with a defect that predates the gate: listed by hand, never inferred.

    Every line carries its owner and the date it must be fixed by:

        <path>  <gate>  <symptom>  | owner: <todo-id or agent-id> | by: YYYY-MM-DD

    A line without both is a defect nobody has taken: it is reported as BASELINE
    UNOWNED on every run, and with --strict-baseline it is not a baseline at all, so
    the gate fails on it. A line past its by date is reported as BASELINE EXPIRED and
    is dropped from the baseline, so the gate fails on the defect it was hiding until
    the defect is fixed or the date is renewed with a written reason in the file.
    """
    known = set()
    strict = '--strict-baseline' in argv
    today = time.strftime('%Y-%m-%d')
    if '--baseline' in argv:
        p = argv[argv.index('--baseline') + 1]
        for line in open(p, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            head, _, meta = line.partition('|')
            words = head.split()
            if not words:
                continue
            path = words[0]
            owner = by = renewed = ''
            for part in meta.split('|'):
                part = part.strip()
                if part.startswith('owner:'):
                    owner = part[len('owner:'):].strip()
                elif part.startswith('by:'):
                    by = part[len('by:'):].strip()
                elif part.startswith('renewed:'):
                    renewed = part[len('renewed:'):].strip()
            if renewed:
                rdate = renewed.split()[0] if renewed.split() else ''
                reason = renewed[len(rdate):].strip()
                if not reason:
                    print('BASELINE RENEWAL WITHOUT REASON %-30s by: %s' % (path, by or '(none)'))
                elif rdate:
                    print('BASELINE RENEWED %-42s by: %s -> %s  reason: %s' % (path, by or '(none)', rdate, reason))
                    by = rdate
            if by and by < today:
                print('BASELINE EXPIRED %-42s by: %s  owner: %s' % (path, by, owner or '(none)'))
                continue
            if not owner or not by:
                print('BASELINE UNOWNED %-42s no owner/by: a defect nobody has taken' % path)
                if strict:
                    continue
            known.add(path)
    return known


def main(argv):
    if '--self-test' in argv:
        return self_test()
    # The value after --baseline is not a page path.
    paths = [a for i, a in enumerate(argv)
             if not a.startswith('--') and not (i and argv[i - 1] == '--baseline')]
    if not paths:
        paths = [p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                 if '/node_modules/' not in p and '/.git/' not in p]
    # A Google Search Console verification file is not a page: it is a 54-byte proof that the owner
    # controls the domain, and editing it loses the verification. Excluded by name and by its own
    # content, not by a wildcard, so a real page cannot hide here.
    def is_verification_file(path):
        try:
            head = open(path, encoding='utf-8', errors='replace').read(120)
        except OSError:
            return False
        return head.lstrip().startswith('google-site-verification:')

    paths = [p for p in paths if not is_verification_file(p)]
    known = load_baseline(argv)
    paths = [p for p in paths if os.path.relpath(p, ROOT) not in known]
    seen, broken, warned = scan(sorted(paths))
    for p, defects in broken:
        rel = os.path.relpath(p, ROOT) if os.path.isabs(p) else p
        for kind, detail in defects:
            print('FAIL %-42s %-22s %s' % (rel, kind, detail))
    for p, warns in warned:
        rel = os.path.relpath(p, ROOT) if os.path.isabs(p) else p
        for kind, detail in warns:
            print('WARN %-42s %-22s %s' % (rel, kind, detail))
    print('\n%d pages checked, %d with a broken head, %d with a canonical warning'
          % (seen, len(broken), len(warned)))
    return 1 if broken else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
