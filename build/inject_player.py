#!/usr/bin/env python3
"""Put the site's player on a page that has clips and no way to play them.

One component, injected from the tree: the page keeps its own text, and everything
this adds is built from what is already there.

  * the section map is built from the clips on disk — a section gets a key only when
    its file exists, so a button can never appear over a missing clip;
  * a section is matched to its heading by the number the heading already carries
    (<span class="num">3</span>), and every clip in this pass was transcribed and
    compared with the section under its number before this script was written;
  * the player bar, the <audio> element and the script are copied from a page that
    already has them, with the map and the audio path rewritten for this page.

Two templates carry sections, and both are read from the page rather than assumed: the
panel page numbers its headings (<span class="num">3</span>), and the accordion page the
sites use marks its sections with id="s3" and a <summary>. The accordion has no heading to
anchor to, so its button goes at the head of the section body, which is where the king
pages already put theirs.

Idempotent: a page that already has id="au" is left alone.

  python3 build/inject_player.py --dry-run     # print what would change
  python3 build/inject_player.py               # write the pages
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFERENCE = os.path.join(ROOT, 'kings', '001-narmr', 'index.html')
H2 = re.compile(r'<h2[^>]*>.*?</h2>', re.S)
NUM = re.compile(r'<span class="num">\s*(\d{1,2})\s*</span>')
BDG = re.compile(r'<span class="bdg[^"]*">.*?</span>', re.S)
CLIP = re.compile(r'^(?P<key>.+)-(?P<part>\d+)\.mp3$')
K1 = re.compile(r'<details class="acc k1" id="(?P<id>[^"]+)">')


def reference():
    html = open(REFERENCE, encoding='utf-8').read()
    start = html.find('<div class="pbar"')
    if start < 0:
        start = html.find('<div class="pl"')
    end = html.find('</audio>', start) + len('</audio>')
    # the block's own wrapper closes right after the audio element; leaving it behind
    # leaves a <div> open in every page it is copied into
    if html[end:end + 6] == '</div>':
        end += len('</div>')
    if start < 0 or end < len('</audio>'):
        raise SystemExit('reference page has no player block')
    block = html[start:end]
    m = re.search(r'<script>\(function\(\)\{\s*var S=\{.*?</script>', html, re.S)
    if not m:
        raise SystemExit('reference page has no player script')
    return block, m.group(0)


def sections(html):
    """{number: (title, end index of its </h2>)} from the headings the page already has."""
    out = {}
    for m in H2.finditer(html):
        tag = m.group(0)
        n = NUM.search(tag)
        if not n:
            continue
        title = re.sub(r'<[^>]+>', '', BDG.sub('', tag))
        title = re.sub(r'^\s*\d{1,2}\s*', '', title).strip()
        out[int(n.group(1))] = (title, m.end())
    return out


def clips(page_dir):
    audio = os.path.join(page_dir, 'audio')
    out = {}
    if not os.path.isdir(audio):
        return out
    for name in sorted(os.listdir(audio)):
        m = CLIP.match(name)
        if m:
            out.setdefault(m.group('key'), []).append(int(m.group('part')))
    return {k: sorted(v) for k, v in out.items()}


def k1_sections(html):
    """{id: (title, index just inside its body)} for the accordion pages, in page order."""
    out = {}
    for m in K1.finditer(html):
        sid = m.group('id')
        if sid in out:
            continue
        pb = html.find('<div class="pbody">', m.end())
        if pb < 0:
            continue
        # The summary is not always the bare tag: a section with a banner carries
        # <summary class="hb">, and matching the literal '<summary>' dropped exactly
        # those sections from the map, so a clip whose section had a banner found no
        # home and the page came out with a clip and no player. Match the tag with
        # whatever attributes it carries, and take the first one inside this section.
        mm = re.search(r'<summary[^>]*>', html[m.end():pb])
        if not mm:
            continue
        sm = m.end() + mm.start()
        sme = html.find('</summary>', sm)
        if sme < 0:
            continue
        # slice from the end of the tag we matched, not from a fixed '<summary>' length:
        # a summary with attributes made the title come out as 'class="hb">…' and the
        # page printed the attribute as text.
        raw = html[m.end() + mm.end():sme]
        raw = re.sub(r'<span class="n">.*?</span>', '', raw, count=1, flags=re.S)
        raw = re.sub(r'<span class="ch">.*?</span>', '', raw, count=1, flags=re.S)
        raw = re.sub(r'<span class="bdg[^"]*">.*?</span>', '', raw, flags=re.S)
        title = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', raw)).strip()
        out[sid] = (title, pb + len('<div class="pbody">'))
    return out


def build_k1(page_rel, block, script, dry):
    path = os.path.join(ROOT, page_rel, 'index.html')
    html = open(path, encoding='utf-8').read()
    have = clips(os.path.join(ROOT, page_rel))
    secs = k1_sections(html)
    wanted = {k: v for k, v in have.items() if k in secs}
    if not wanted:
        return None
    entries = []
    for sid, (title, _) in secs.items():
        entries.append('"%s": ["%s", %d]' % (sid, title.replace('"', '\\"'), len(have.get(sid, []))))
    new_script = re.sub(r'var S=\{[^}]*\}', 'var S={%s}' % ', '.join(entries), script, count=1)
    # the whole src expression, not just its first literal: replacing the literal alone
    # left the original "+id+"-"+n+".mp3" in place and built .../s1-1.mp3s1-1.mp3
    new_script = re.sub(r'au\.src="[^"]*"\+id\+"-"\+n\+"\.mp3[^;]*;',
                        'au.src="/%s/audio/"+id+"-"+n+".mp3?v=r20261223";' % page_rel, new_script, count=1)
    out = html
    for sid in sorted(wanted, key=lambda k: -secs[k][1]):
        title = secs[sid][0]
        btn = ('<button class="lbtn" type="button" data-s="%s" data-title="%s" aria-label="استمع إلى قسم %s">'
               '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
               '<path d="M7 4.5v15a1 1 0 001.5.86l12-7.5a1 1 0 000-1.72l-12-7.5A1 1 0 007 4.5z"/></svg>'
               '<span>استمع لهذا القسم</span></button>'
               % (sid, title.replace('"', '&quot;'), title.replace('"', '&quot;')))
        pos = secs[sid][1]
        out = out[:pos] + btn + out[pos:]
    host = '</main>' if '</main>' in out else '</body>'
    out = out.replace(host, block + host, 1)
    out = out.replace('</body>', new_script + '\n</body>', 1)
    if not dry:
        open(path, 'w', encoding='utf-8').write(out)
    return {'page': page_rel, 'buttons': len(wanted), 'skipped': sorted(set(have) - set(wanted))}


def build(page_rel, block, script, dry):
    page_dir = os.path.join(ROOT, page_rel)
    path = os.path.join(page_dir, 'index.html')
    html = open(path, encoding='utf-8').read()
    if 'id="au"' in html:
        return None
    if K1.search(html):
        return build_k1(page_rel, block, script, dry)
    have = clips(page_dir)
    heads = sections(html)
    wanted, skipped = {}, []
    for key, parts in sorted(have.items()):
        m = re.match(r'^s(\d+)$', key)
        num = int(m.group(1)) if m else None
        if num is None or num not in heads:
            skipped.append(key)
            continue
        wanted[key] = {'title': heads[num][0], 'parts': len(parts), 'num': num}
    # The map the player reads, in the page's own shape. A page with no clip yet still gets
    # its shell: the bar is hidden until a button starts it, and a page that has no player
    # cannot be given one tonight by a recording pass, only by another edit like this one.
    order = sorted(heads)
    if wanted:
        order = sorted(set(order) | set(wanted[k]['num'] for k in wanted))
    parts_of = {v['num']: v['parts'] for v in wanted.values()}
    titles = {n: heads[n][0] for n in order if n in heads}
    entries = []
    for n in order:
        if n not in titles:
            continue
        # The count comes from the clips on disk, never from the page: a section with no
        # file says 0, so the map can never claim a part that is not there.
        parts = parts_of.get(n, 0)
        entries.append('"s%d": ["%s", %d]' % (n, titles[n].replace('"', '\\"'), parts))
    entries = ', '.join(entries)
    if not entries:
        return None
    new_map = 'var S={%s}' % entries
    new_script = re.sub(r'var S=\{[^}]*\}', new_map, script, count=1)
    # the whole src expression, not just its first literal: replacing the literal alone
    # left the original "+id+"-"+n+".mp3" in place and built .../s1-1.mp3s1-1.mp3
    new_script = re.sub(r'au\.src="[^"]*"\+id\+"-"\+n\+"\.mp3[^;]*;',
                        'au.src="/%s/audio/"+id+"-"+n+".mp3?v=r20261223";' % page_rel, new_script, count=1)

    # one button per section that has a clip, right after its heading
    # Running the injector twice used to leave two players on one section: the older one
    # from a previous run, without a data-title, next to the new one. Both carry data-s,
    # so the player script bound both and one press started two players. Every existing
    # player for these sections goes first, then the positions are read again from the
    # page the removals produced — removing text moves every offset after it.
    out = html
    for key in wanted:
        out = re.sub(r'<button\b[^>]*class="[^"]*lbtn[^"]*"[^>]*data-s="%s"[^>]*>.*?</button>'
                     % re.escape(key), '', out, flags=re.S)
    heads = sections(out)
    for key in sorted(wanted, key=lambda k: -wanted[k]['num']):
        v = wanted[key]
        _t = v['title'].replace('"', '&quot;')
        btn = ('<button class="lbtn" type="button" data-s="%s" data-title="%s" aria-label="استمع إلى قسم %s">'
               '<span>استمع لهذا القسم</span><small>صوت اصطناعي</small></button>'
               % (key, _t, _t))
        pos = heads[v['num']][1]
        out = out[:pos] + btn + out[pos:]

    if 'listen.css' not in out:
        out = out.replace('<link rel="stylesheet" href="/assets/fonts.css?v=1">',
                          '<link rel="stylesheet" href="/assets/fonts.css?v=1">\n'
                          '<link rel="stylesheet" href="/assets/listen.css?v=2">', 1)
    host = '</main>' if '</main>' in out else '</body>'
    out = out.replace(host, block + host, 1)
    out = out.replace('</body>', new_script + '\n</body>', 1)

    if not dry:
        open(path, 'w', encoding='utf-8').write(out)
    return {'page': page_rel, 'buttons': len(wanted), 'skipped': skipped}


def main(argv):
    dry = '--dry-run' in argv
    block, script = reference()
    only = argv[argv.index('--page') + 1] if '--page' in argv else None
    pages = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in ('.git', 'node_modules', 'build', 'data', 'assets'))
        if 'index.html' in files and os.path.isdir(os.path.join(base, 'audio')):
            rel = os.path.relpath(base, ROOT).replace(os.sep, '/')
            # A page with no clip keeps no player: check_audio_source fails a player that
            # looks live and has nothing behind it, so the shell waits for the first clip.
            pages.append(rel)
    if only:
        pages = [p for p in pages if p == only]
    done = 0
    buttons = 0
    for rel in sorted(pages):
        r = build(rel, block, script, dry)
        if not r:
            continue
        done += 1
        buttons += r['buttons']
        print('%-44s buttons=%-2d %s' % (r['page'], r['buttons'],
              ('skipped: ' + ', '.join(r['skipped'])) if r['skipped'] else ''))
    print('%s %d page(s), %d button(s)' % ('would inject' if dry else 'injected', done, buttons))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
