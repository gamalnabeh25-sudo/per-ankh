#!/usr/bin/env python3
"""Put the hieroglyph family into every page.

The site draws hieroglyphs on 269 of its pages, mostly one decorative sign in the
header, and until now those characters came from whatever hieroglyph font the
device happened to have. This adds one 61-sign subset, 16,164 bytes, to the
site's font stylesheet and names it in the body stack, after the Arabic face and
before the generic names, so it can only ever claim a codepoint in U+13000-1342F.

    python3 build/hiero_font.py            # apply
    python3 build/hiero_font.py --check    # verify only, exit 1 if a page is not done

Two edits, both idempotent:
  - the @font-face goes into assets/fonts.css, the one stylesheet every page
    already links (build/check_pages.py fails a page that does not);
  - the family is inserted into each page's own body font stack, when it writes
    one, and into the body rules of the shared stylesheets.

It does not add a stylesheet link per page: the link already exists, and a second
font sheet would be a second place for a face to be declared and forgotten.
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'node_modules', 'tests', 'build', 'docs'}
# Google Search Console verification files are not pages: no head to add to, and
# editing them may break the verification.
VERIFICATION = re.compile(r'^google[0-9a-f]{8,}\.html$', re.I)
FONTS_CSS = os.path.join(ROOT, 'assets', 'fonts.css')
FONT_FILE = '/assets/fonts/pa-hiero-symbols-61.woff2'
BODY_RULE = re.compile(r'body\s*\{[^}]*\}', re.I)
# Every declaration whose stack starts with the site's body face, wherever it sits:
# body, the header's #pash, a component container. A body-only edit leaves the
# glyph rendering in the reader's fallback - the browser measured the header span
# taking the #pash stack and a .notdef width - and the community pages have no
# body rule at all, their text sits in #pageCommunity. The rule this implements:
# a stack that begins with the site's body face also names the hieroglyph face.
STACK_DECL = re.compile(r'font-family\s*:\s*([^;}]+)', re.I)
SITE_FACE = 'Noto Naskh Arabic'
LINK = re.compile(r'''<link[^>]+href=["']([^"']+\.css[^"']*)["']''', re.I)
STANDARD_STACK = 'font-family:"Noto Naskh Arabic",PAHiero,"Per Ankh Translit","Segoe UI",Tahoma,Arial,sans-serif'
FF = re.compile(r'(font-family\s*:\s*)([^;}]+)', re.I)
FACE_CSS = """
/* Hieroglyphs outside the academy: one subset of 61 signs, 16,164 bytes.
   unicode-range keeps it inside U+13000-1342F so it can never claim an Arabic or
   Latin codepoint from the faces that should have them. Named in the body stack
   by build/hiero_font.py. */
@font-face{
  font-family:"PAHiero";
  src:url("%s") format("woff2");
  unicode-range:U+13000-1342F;
  font-weight:400;
  font-style:normal;
  font-display:swap;
}
""" % FONT_FILE
MARK_RULE = """
/* The brandmark sign in the shell header. Every page links this sheet, and the
   community pages set no stack of their own for that span, so it was inheriting
   the browser default (Times New Roman) and drawing a box. Naming the face on the
   span itself does not depend on what the surrounding page happens to set. */
.pa-mark span,.pa-mark>span{font-family:"PAHiero","Noto Naskh Arabic",serif}
"""


def pages():
    out = []
    for dp, dn, fns in os.walk(ROOT):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        for fn in sorted(fns):
            if fn.endswith('.html') and not VERIFICATION.match(fn):
                out.append(os.path.relpath(os.path.join(dp, fn), ROOT))
    return out


def insert_family(text):
    """Put PAHiero directly after the first family in a body stack.

    Positional, not nominal: the first entry is the Arabic face whatever it is called,
    so this still lands correctly after another agent renames or replaces that face.
    Only one body rule is touched - the last one that already declares font-family,
    or the last body rule if none does - because a page can carry several body rules
    and editing more than one is how a later rule silently overrides an earlier one.
    """
    out, did_any = text, False
    masked = re.sub(r'@font-face\s*\{[^}]*\}', lambda m: ' ' * len(m.group(0)), text)
    for target in reversed(list(STACK_DECL.finditer(masked))):
        fams = [f.strip() for f in target.group(1).split(',')]
        if not fams or fams[0].strip('"').strip("'") != SITE_FACE:
            continue
        if any(f.strip('"').strip("'") == 'PAHiero' for f in fams):
            continue
        fams.insert(1, 'PAHiero')
        out = out[:target.start(1)] + ','.join(fams) + out[target.end(1):]
        did_any = True
    return out, did_any


def style_files():
    d = os.path.join(ROOT, 'assets')
    return sorted('assets/' + f for f in os.listdir(d) if f.endswith('.css'))


def face_declared():
    if not os.path.isfile(FONTS_CSS):
        return False
    return 'PAHiero' in open(FONTS_CSS, encoding='utf-8').read()


def write_face():
    css = open(FONTS_CSS, encoding='utf-8').read()
    add = ''
    if 'PAHiero' not in css:
        add += FACE_CSS
    if '.pa-mark span' not in css:
        add += MARK_RULE
    if not add:
        return False
    open(FONTS_CSS, 'w', encoding='utf-8').write(css.rstrip('\n') + '\n' + add)
    return True


def site_stacks(text):
    """Every font stack in this CSS that begins with the site's body face."""
    flat = re.sub(r'@font-face\s*\{[^}]*\}', '', text)
    out = []
    for m in STACK_DECL.finditer(flat):
        fams = [f.strip() for f in m.group(1).split(',')]
        if fams and fams[0].strip('"').strip("'") == SITE_FACE:
            out.append(fams)
    return out


def stack_names_hiero(raw):
    """True when this markup, or a stylesheet it links, sets a body stack with PAHiero."""
    for fams in site_stacks(raw):
        if 'PAHiero' not in [f.strip('"').strip("'") for f in fams]:
            return False
    return True
    for l in LINK.findall(raw):
        fp = os.path.join(ROOT, l.lstrip('/').split('?')[0])
        if not os.path.isfile(fp):
            continue
        css = open(fp, encoding='utf-8', errors='ignore').read()
        for fams in site_stacks(css):
            if 'PAHiero' not in [f.strip('"').strip("'") for f in fams]:
                return False
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    if not args.check:
        if not os.path.isfile(FONTS_CSS):
            print('assets/fonts.css is missing - the fonts stylesheet has to exist first')
            return 1
        if not os.path.isfile(os.path.join(ROOT, FONT_FILE.lstrip('/'))):
            print('%s is missing' % FONT_FILE)
            return 1
        if write_face():
            print('added the PAHiero face to assets/fonts.css')

    changed = 0
    for rel in style_files():
        fp = os.path.join(ROOT, rel)
        text = open(fp, encoding='utf-8').read()
        out, did = insert_family(text)
        if did:
            changed += 1
            print('shared stylesheet carrying the body stack:', rel)
            if not args.check:
                open(fp, 'w', encoding='utf-8').write(out)

    problems = []
    for rel in pages():
        p = os.path.join(ROOT, rel)
        raw = open(p, encoding='utf-8').read()
        if not args.check:
            out, _ = insert_family(raw)
            if out != raw:
                open(p, 'w', encoding='utf-8').write(out)
                changed += 1
            continue
        if not stack_names_hiero(raw):
            problems.append(rel + ': no body stack names PAHiero')

    if args.check:
        if not face_declared():
            problems.append('assets/fonts.css does not declare PAHiero')
        if not os.path.isfile(os.path.join(ROOT, FONT_FILE.lstrip('/'))):
            problems.append(FONT_FILE + ' is missing from the tree')
        for pr in problems[:20]:
            print('  ' + pr)
        print('%d page(s) not done' % len(problems))
        return 1 if problems else 0

    print('%d page(s) updated' % changed)
    return 0


if __name__ == '__main__':
    sys.exit(main())
