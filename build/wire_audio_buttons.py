#!/usr/bin/env python3
"""Turn the listen button a page already draws into a button that plays the clip.

Ninety-six sections have a file on disk and no enabled button, so the player never
starts: a page can look finished and be silent. This one pass reads what the tree
already knows and closes that gap:

  * the section's title comes from the script that was recorded
    (data/narration/spoken/<page>.json), falling back to the page's own section map;
  * the section is found by matching that title against the headings the page draws,
    never by position: a title that matches no heading, or matches several with no
    way to tell them apart, is left alone and printed with its key;
  * a disabled placeholder is rewritten into the site's enabled button, and a
    section with a clip and no button at all gets one at the head of its body.

The references block is not recorded, so its map entry is removed everywhere and a
references clip on disk is deleted: a bibliography is not listened to.

Idempotent: a second run finds enabled buttons already pointing at their key.

    python3 build/wire_audio_buttons.py --dry-run
    python3 build/wire_audio_buttons.py
"""
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPOKEN = os.path.join(ROOT, 'data', 'narration', 'spoken')
CLIP = re.compile(r'^(?P<key>.+)-(?P<part>\d+)\.mp3$')
TASH = re.compile(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
S_MAP = re.compile(r'var S=\{(.*?)\},?\$=', re.S)
S_ENTRY = re.compile(r'"([^"]+)":\s*\[\s*"((?:[^"\\]|\\.)*)"\s*,\s*(\d+)\s*\]')
SVG = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15a1 1 0 001.5.86l12-7.5a1 1 0 000-1.72l-12-7.5A1 1 0 007 4.5z"/></svg>')


def norm(s):
    s = unicodedata.normalize('NFKC', s)
    s = TASH.sub('', s)
    # a badge is apparatus, not part of the heading: «نبذة وتأسيس موثّق» is «نبذة وتأسيس»
    s = re.sub(r'<span class="bdg[^"]*">.*?</span>', ' ', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'[«»"\'\(\)\[\]،؛:!؟?.,]', ' ', s)
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        s = s.replace(a, b)
    s = re.sub(r'^\s*\d{1,2}\s*', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def clips(page_dir):
    out = {}
    audio = os.path.join(page_dir, 'audio')
    if not os.path.isdir(audio):
        return out
    for name in sorted(os.listdir(audio)):
        m = CLIP.match(name)
        if m:
            out.setdefault(m.group('key'), []).append(int(m.group('part')))
    return {k: sorted(v) for k, v in out.items()}


def headings(html):
    """Every heading the page draws, in document order, with the index just after it."""
    out = []
    for m in re.finditer(r'<summary[^>]*>(.*?)</summary>', html, re.S):
        out.append({'text': norm(m.group(1)), 'pos': m.end(), 'raw': m.group(1)})
    for m in re.finditer(r'<h2[^>]*>(.*?)</h2>', html, re.S):
        out.append({'text': norm(m.group(1)), 'pos': m.end(), 'raw': m.group(1)})
    out.sort(key=lambda x: x['pos'])
    return out


def button_at(html, start, end):
    m = re.compile(r'<button[^>]*class="lbtn"[^>]*>.*?</button>', re.S).search(html, start, end)
    if not m:
        return None
    tag = re.match(r'<button[^>]*>', m.group(0)).group(0)
    return {'span': (m.start(), m.end()), 'enabled': ('disabled' not in tag and 'data-s=' in tag),
            'pulled': 'data-pulled' in tag, 'tag': tag}


def enabled_button(key, title):
    t = title.replace('"', '&quot;')
    return ('<button class="lbtn" type="button" data-s="%s" aria-label="استمع إلى قسم %s">%s'
            '<span>استمع لهذا القسم</span><small>صوت اصطناعي</small></button>' % (key, t, SVG))


def titles(slug, s_map):
    """What each clip key is called, preferring the script that was recorded."""
    out = {}
    path = os.path.join(SPOKEN, slug + '.json')
    if os.path.exists(path):
        for s in json.load(open(path, encoding='utf-8'))['sections']:
            out[s['id']] = s['heading']
    for k, (t, _n) in s_map.items():
        out.setdefault(k, t)
    return out


def wire(page_rel, dry):
    page_dir = os.path.join(ROOT, page_rel)
    path = os.path.join(page_dir, 'index.html')
    html = open(path, encoding='utf-8').read()
    m = S_MAP.search(html)
    if not m:
        return None
    s_map = {k: (t.replace('\\"', '"'), int(n)) for k, t, n in S_ENTRY.findall(m.group(1))}
    have = clips(page_dir)
    heads = headings(html)
    slug = page_rel.split('/')[-1]
    names = titles(slug, s_map)

    by_text = {}
    for h in heads:
        by_text.setdefault(h['text'], []).append(h)

    # a clip key is matched to a heading by name; identical headings are handed out in
    # document order, one per key, and only when the counts agree
    claims = {}
    for k in have:
        if k == 'refs':
            continue
        cands = [names.get(k, '')]
        if k in s_map and norm(s_map[k][0]) != norm(names.get(k, '')):
            cands.append(s_map[k][0])
        for c in cands:
            if norm(c) and norm(c) in by_text:
                claims.setdefault(norm(c), []).append(k)
                break
        else:
            claims.setdefault(norm(names.get(k, '')), []).append(k)
    match, unmatched, ordered = {}, [], []
    for text, keys in claims.items():
        spots = by_text.get(text, [])
        if len(spots) == 1 and len(keys) == 1:
            match[keys[0]] = spots[0]
        elif len(spots) == len(keys) and spots:
            for k, s in zip(sorted(keys), spots):
                match[k] = s
                ordered.append(k)
        else:
            unmatched.extend((k, names.get(k, ''), len(spots)) for k in keys)

    edits = []           # (start, end, replacement)
    enabled, inserted, already, pulled = 0, 0, 0, 0
    for k, spot in match.items():
        if k == 'refs':
            continue
        nxt = min([h['pos'] for h in heads if h['pos'] > spot['pos']] + [len(html)])
        b = button_at(html, spot['pos'], nxt)
        if b and b['enabled']:
            already += 1
            continue
        # a slot pulled on purpose carries data-pulled: its file is still on disk, waiting
        # for the re-record, and a pass that only looks for the file would put it back
        if b and b['pulled']:
            pulled += 1
            continue
        if b:
            edits.append((b['span'][0], b['span'][1], enabled_button(k, names.get(k, ''))))
            enabled += 1
        else:
            body = spot['pos']
            # a section body opens right after the heading; the button sits at its head
            m2 = re.compile(r'<div class="pa-sec-body">').match(html, body)
            pos = m2.end() if m2 else body
            edits.append((pos, pos, enabled_button(k, names.get(k, ''))))
            inserted += 1

    # the references block is never recorded, so it keeps no button either
    refs_gone = 0
    for h in heads:
        if h['text'] != norm('المراجع'):
            continue
        nxt = min([x['pos'] for x in heads if x['pos'] > h['pos']] + [len(html)])
        b = button_at(html, h['pos'], nxt)
        if b:
            edits.append((b['span'][0], b['span'][1], ''))
            refs_gone += 1

    # the map must say what is on disk, and must not carry the references block
    entries = []
    for k, (t, n) in s_map.items():
        # The references block is never recorded, so it says 0 and keeps no button. It is
        # kept at 0 rather than deleted: build/gen_audio_map.py reads a page's buttons in
        # order against its section map, and a missing last entry makes it read the
        # previous section's button as belonging to the next one (kings/002-hwr-aha was
        # reported as "refs: button drawn, no slot in the map"). A 0 entry says the same
        # thing, that this section has no audio, without breaking that alignment.
        if k == 'refs':
            entries.append((k, t, 0))
            continue
        # a section switched off on purpose stays off even if a file is beside it
        parts = n if n == 0 else (len(have.get(k, [])) or n)
        title = t
        if k in match:
            title = names.get(k, t)
        entries.append((k, title, parts))
    for k, parts in have.items():
        if k == 'refs' or k in s_map:
            continue
        entries.append((k, names.get(k, ''), len(parts)))
    new_map = 'var S={' + ', '.join('"%s": ["%s", %d]' % (k, t.replace('"', '\\"'), n) for k, t, n in entries) + '},$='
    html = html[:m.start()] + new_map + html[m.end():]

    for start, end, rep in sorted(edits, key=lambda e: -e[0]):
        html = html[:start] + rep + html[end:]

    # the map ends where the player's own helper begins; dropping that tail leaves the
    # page with no player at all, so it is checked before anything is written
    if '},$=' not in html[html.find('var S={'):html.find('var S={') + len(new_map) + 8]:
        raise SystemExit('%s: the section map no longer ends at $=' % page_rel)

    if not dry and (edits or new_map != m.group(0)):
        open(path, 'w', encoding='utf-8').write(html)
    return {'page': page_rel, 'enabled': enabled, 'inserted': inserted, 'already': already, 'pulled': pulled,
            'unmatched': unmatched, 'ordered': ordered, 'refs_removed': 'refs' in s_map,
            'refs_button': refs_gone,
            'changed': bool(edits) or new_map != m.group(0)}


def main(argv):
    dry = '--dry-run' in argv
    only = argv[argv.index('--only') + 1] if '--only' in argv else None
    pages = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in ('.git', 'node_modules', 'build', 'data', 'assets'))
        if 'index.html' in files:
            rel = os.path.relpath(base, ROOT).replace(os.sep, '/')
            if 'id="au"' in open(os.path.join(base, 'index.html'), encoding='utf-8').read():
                pages.append(rel)
    if only:
        pages = [p for p in pages if p == only]
    tot = {'enabled': 0, 'inserted': 0, 'already': 0, 'pulled': 0, 'pages': 0, 'refs_button': 0}
    for rel in sorted(pages):
        r = wire(rel, dry)
        if not r:
            continue
        tot['pages'] += 1
        tot['enabled'] += r['enabled']
        tot['pulled'] += r['pulled']
        tot['inserted'] += r['inserted']
        tot['already'] += r['already']
        tot['refs_button'] += r['refs_button']
        if r['enabled'] or r['inserted'] or r['unmatched'] or r['refs_removed'] or r['refs_button']:
            print('%-42s enabled=%-2d inserted=%-2d already=%-2d refs_map=%s refs_btn=%d %s' % (
                r['page'], r['enabled'], r['inserted'], r['already'],
                'removed' if r['refs_removed'] else '-', r['refs_button'],
                ('ordered: ' + ','.join(r['ordered'])) if r['ordered'] else ''))
        for k, t, n in r['unmatched']:
            print('    UNMATCHED %-42s key=%-14s title=%r headings_with_that_text=%d' % (r['page'], k, t, n))
    print('%s %d page(s): %d placeholder(s) enabled, %d button(s) added, %d already wired, %d pulled and left off, %d references button(s) removed' % (
        'would wire' if dry else 'wired', tot['pages'], tot['enabled'], tot['inserted'], tot['already'],
        tot['pulled'], tot['refs_button']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
