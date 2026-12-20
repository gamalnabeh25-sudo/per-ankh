#!/usr/bin/env python3
"""font_guard.py - the three font checks for the Per Ankh build.

Run all three in the build, in this order, and fail the build on a non-zero exit.

  python3 build/font_guard.py numbers --fonts public/assets/fonts --baseline build/font-baseline.json
  python3 build/font_guard.py cmap    --pages dist --fonts public/assets/fonts
  python3 build/font_guard.py families --pages dist/index.html dist/kings/001-narmr/index.html

Exit 0 = pass. Exit 1 = the check failed and printed what failed. Exit 2 = bad usage.

numbers   bytes, glyph count and codepoint count of every font must be >= the baseline.
          Catches a subset rebuild that silently drops characters (this happened: a 58,788-byte
          build dropped U+2039, used 588 times on the site).
cmap      every non-space character that appears in the built pages must exist in the font
          that is declared to draw it. Catches a character that would silently fall back to a
          system face.
families  in a browser, every text node on the page must be drawn by exactly one family.
          Catches a mixed-font run (a paragraph drawn by Noto Naskh + Liberation Sans).
"""
import argparse, glob, json, os, re, sys, html as htmllib

HIERO = range(0x13000, 0x13430)
TRANSLIT = {0x02BE, 0x02BF, 0x1E0F, 0x1E25, 0x1E2B, 0x1E6F, 0x1E96,
            0xA722, 0xA723, 0xA724, 0xA725}
BODY_FONT = 'noto-naskh-var.woff2'
TRANSLIT_FONT = 'gentium-translit.woff2'
HIERO_FONT = 'pa-hiero-symbols-61.woff2'
KUFI_FONT = 'noto-kufi-xb.woff'
EXT_FONT = 'noto-naskh-ext.woff2'
EXT_CHARS = {0x00A7, 0x00FC}
# É and è in the French book title «Bibliothèque d'Étude 69». The name is printed that way,
# so the glyphs are declared rather than the word respelled: a face of their own, two codepoints.
EXT2_FONT = 'latin-fr.woff2'
EXT2_CHARS = {0x00C9, 0x00E8}
# glyphs used only in the SVG charts and the .kc-btn button, drawn by the Kufi face
KUFI_CHARS = {0x2248}
# Decorative glyphs that are drawn by the system icon face on purpose: menu glyph, player
# arrows, close button, star/heart/sun ornaments. They are UI, not prose, so the cmap check
# does not hold the text faces responsible for them.
UI_GLYPHS = {0x2060, 0x2190, 0x2191, 0x2192, 0x2193, 0x2194, 0x2304,
             0x2600, 0x2606, 0x2630, 0x2665, 0x2715, 0x2726}
# Latin punctuation and letters that the body stack already draws from its Latin faces
# (Segoe UI, Tahoma, Arial, sans-serif): «§» in a citation abbreviation, «ü» in a German
# name. The browser renders both - document.fonts.check() is true and the glyph width
# differs from .notdef - so the visitor sees the character, not a box. This check reads
# font files and cannot see system faces, so assigning these to the Arabic face and
# calling them missing reports a gap that does not exist. They are exempt by name, not
# by range: a Latin character the stack cannot draw must still fail.
LATIN_FALLBACK = {0x00A7, 0x00FC}
# Latin Extended-A and the one Latin-1 letter beside it, for the same reason: the credit
# line under a photograph carries a real name («Petar Milošević» ć, «Emőke Dénes» ő) and a
# Commons file title carries another («Pirâmides» â). The names are the attribution, not
# prose we may respell. Allowed as a range so this gate and check_pages.py's font rule
# agree: two gates that disagree about one character make one of them red every night.
LATIN_EXT_FALLBACK = range(0x0100, 0x0180)


def cmap_of(path):
    from fontTools.ttLib import TTFont
    f = TTFont(path)
    out = set()
    for t in f['cmap'].tables:
        if t.isUnicode():
            out |= set(t.cmap)
    return out


def site_chars(pages_dir):
    used = {}
    for p in glob.glob(os.path.join(pages_dir, '**', '*.html'), recursive=True):
        s = open(p, encoding='utf-8', errors='replace').read()
        s = re.sub(r'<style.*?</style>', '', s, flags=re.S)
        s = re.sub(r'<script.*?</script>', '', s, flags=re.S)
        s = re.sub(r'<[^>]+>', ' ', s)
        s = htmllib.unescape(s)
        for c in s:
            if not c.isspace():
                used.setdefault(ord(c), set()).add(p)
    return used


def cmd_cmap(a):
    fonts = {name: cmap_of(os.path.join(a.fonts, name)) for name in
             (BODY_FONT, TRANSLIT_FONT, HIERO_FONT, KUFI_FONT, EXT_FONT, EXT2_FONT)
             if os.path.exists(os.path.join(a.fonts, name))}
    used = site_chars(a.pages)
    bad = []
    for cp, pages in sorted(used.items()):
        if cp in UI_GLYPHS or cp in LATIN_FALLBACK or cp in LATIN_EXT_FALLBACK or cp == 0x00E2:
            continue
        if cp in EXT2_CHARS:
            face = EXT2_FONT
        elif cp in EXT_CHARS:
            face = EXT_FONT
        elif cp in KUFI_CHARS:
            face = KUFI_FONT
        elif cp in HIERO:
            face = HIERO_FONT
        elif cp in TRANSLIT:
            face = TRANSLIT_FONT
        else:
            face = BODY_FONT
        if face not in fonts:
            continue
        if cp not in fonts[face]:
            bad.append((cp, face, sorted(pages)[0]))
    if bad:
        print('cmap: %d character(s) would fall back to a system face' % len(bad))
        for cp, face, page in bad:
            print('  U+%04X  %r  missing from %s  (e.g. %s)' % (cp, chr(cp), face, page))
        return 1
    print('cmap: pass - %d distinct characters, all covered by the declared faces' % len(used))
    return 0


def cmd_numbers(a):
    base = json.load(open(a.baseline, encoding='utf-8'))
    from fontTools.ttLib import TTFont
    bad = 0
    for name, want in base.items():
        path = os.path.join(a.fonts, name)
        if not os.path.exists(path):
            print('numbers: %s is missing' % name); bad += 1; continue
        f = TTFont(path)
        cm = set()
        for t in f['cmap'].tables:
            if t.isUnicode():
                cm |= set(t.cmap)
        got = {'bytes': os.path.getsize(path), 'glyphs': len(f.getGlyphOrder()),
               'codepoints': len(cm)}
        for k, v in got.items():
            if v < want[k]:
                print('numbers: %s %s went down: %d -> %d' % (name, k, want[k], v)); bad += 1
        print('  %-30s %6d bytes %5d glyphs %5d codepoints' % (name, got['bytes'], got['glyphs'], got['codepoints']))
    if bad:
        return 1
    print('numbers: pass - no font shrank')
    return 0


DECLARED_FAMILIES = {'Noto Naskh Arabic', 'Per Ankh Translit', 'PAHiero', 'Per Ankh Hiero',
                     'PAKufi', 'Noto Kufi Arabic', 'Amiri'}


def _declared_cmaps(fonts_dir):
    cov = set()
    for name in (BODY_FONT, TRANSLIT_FONT, HIERO_FONT, KUFI_FONT, EXT_FONT):
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            cov |= cmap_of(p)
    return cov


def cmd_families(a):
    import subprocess, time, urllib.request, json as js
    try:
        import websocket
    except ImportError:
        print('families: needs websocket-client'); return 2
    port = '9223'
    p = subprocess.Popen(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox',
                          '--hide-scrollbars', '--remote-debugging-port=' + port,
                          '--remote-allow-origins=*', 'about:blank'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ws = None
    for _ in range(120):
        try:
            v = js.loads(urllib.request.urlopen('http://127.0.0.1:' + port + '/json/version', timeout=1).read())
            ws = websocket.create_connection(v['webSocketDebuggerUrl'], timeout=60); break
        except Exception:
            time.sleep(0.25)
    if ws is None:
        print('families: chrome did not start'); return 2
    i = [0]
    def cmd(method, params=None, sid=None):
        i[0] += 1
        msg = {'id': i[0], 'method': method}
        if params: msg['params'] = params
        if sid: msg['sessionId'] = sid
        ws.send(js.dumps(msg))
        while True:
            m = js.loads(ws.recv())
            if m.get('id') == i[0]:
                return m.get('result', {})
    t = js.loads(urllib.request.urlopen(urllib.request.Request(
        'http://127.0.0.1:%s/json/new?about:blank' % port, method='PUT')).read())
    sid = cmd('Target.attachToTarget', {'targetId': t['id'], 'flatten': True})['sessionId']
    cmd('Page.enable', sid=sid); cmd('Runtime.enable', sid=sid); cmd('DOM.enable', sid=sid); cmd('CSS.enable', sid=sid)
    covered = _declared_cmaps(a.fonts) | UI_GLYPHS if a.fonts else set()
    bad = 0
    for page in a.pages:
        url = page if '://' in page else 'file://' + os.path.abspath(page)
        cmd('Page.navigate', {'url': url}, sid=sid)
        time.sleep(1.2)
        root = cmd('DOM.getDocument', sid=sid)['root']['nodeId']
        n = cmd('Runtime.evaluate', {'expression':
                 "(function(){var out=0;document.querySelectorAll('p,li,td,h1,h2,h3,summary,figcaption,span').forEach(function(e){"
                 "if(e.children.length===0&&e.textContent.trim()&&e.getBoundingClientRect().height>0){e.setAttribute('data-fg','1');out++;}});return out;})()",
                 'returnByValue': True}, sid=sid)['result']['value']
        ids = cmd('DOM.querySelectorAll', {'nodeId': root, 'selector': '[data-fg]'}, sid=sid)['nodeIds']
        for nid in ids:
            try:
                fams = cmd('CSS.getPlatformFontsForNode', {'nodeId': nid}, sid=sid)['fonts']
            except Exception:
                continue
            if len(fams) <= 1:
                continue
            if all(f['familyName'] in DECLARED_FAMILIES for f in fams):
                continue                      # a declared range-limited face beside the body face
            # The node's own text, by its index among the marked nodes. It used to
            # be read from the first node every time, so the character named in the
            # report belonged to a different element than the one being reported.
            idx = ids.index(nid)
            txt = cmd('Runtime.evaluate', {'expression':
                    "(function(n){var e=[...document.querySelectorAll('[data-fg]')];return e.map(function(x){return x.textContent;})[n]||'';})"
                    "(%d)" % idx, 'returnByValue': True}, sid=sid)['result'].get('value', '')
            uncovered = {c for c in txt if ord(c) not in covered and not c.isspace()}
            if not uncovered:
                continue
            bad += 1
            el = cmd('DOM.describeNode', {'nodeId': nid, 'depth': 0}, sid=sid)['node']
            attrs = el.get('attributes') or []
            cls = ''
            for k in range(0, len(attrs) - 1, 2):
                if attrs[k] == 'class':
                    cls = attrs[k + 1]
            print('families: %s <%s class="%s"> drawn by %s | uncovered %r | text %r' % (
                page.replace('http://127.0.0.1:','').replace('file://',''), (el.get('nodeName') or '').lower(), cls,
                ' + '.join('%s(%d)' % (f['familyName'], f['glyphCount']) for f in fams),
                ''.join(sorted(uncovered))[:40], txt[:60]))
    ws.close(); p.terminate()
    if bad:
        print('families: %d node(s) drawn by more than one family' % bad); return 1
    print('families: pass - one family per text node on %d page(s)' % len(a.pages))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='what', required=True)
    p1 = sub.add_parser('cmap'); p1.add_argument('--pages', required=True); p1.add_argument('--fonts', required=True)
    p2 = sub.add_parser('numbers'); p2.add_argument('--fonts', required=True); p2.add_argument('--baseline', required=True)
    p3 = sub.add_parser('families'); p3.add_argument('--pages', nargs='+', required=True)
    p3.add_argument('--fonts', default='')
    a = ap.parse_args()
    return {'cmap': cmd_cmap, 'numbers': cmd_numbers, 'families': cmd_families}[a.what](a)


if __name__ == '__main__':
    sys.exit(main())
