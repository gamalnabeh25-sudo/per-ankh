#!/usr/bin/env python3
"""Give a page that already has clips the same player every other page has.

Eighteen pages carry audio and no player at all: their template predates the
player, so `audio/*.mp3` sits beside the page and nothing can reach it. The user
asked for the player to be opened on them, in his words with the same element the
other pages use -- not a new button and not a new place.

So this copies the player out of a page that has one (beliefs/atum) and puts it in
the pages that do not: the progress bar, the player panel, the <audio> element and
the script that drives them, with the page's own audio path and its own map of
section id -> title, part count. One button goes after each section's <h2>.

  python3 build/open_player.py --check     # say what would change
  python3 build/open_player.py --apply     # change the pages
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DONOR = os.path.join(ROOT, 'beliefs/divinities/index.html')
PLAYER = re.compile(r'<div class="pl" id="pl".*?</script>', re.S)
PBAR = '<div class="pbar" id="pbar"></div>'
SMAP = re.compile(r'(var S\s*=\s*)\{.*?\}(\s*,\s*[A-Za-z_$])', re.S)
# The whole assignment, not just the quoted directory: matching the quoted part
# alone left the donor's own `+id+"-"+n+".mp3?v=r55"` behind it, so the player
# asked for ".../s1-1.mp3?v=r8s1-1.mp3?v=r55" -- a URL that does not exist.
SRC = re.compile(r'au\.src=[^;]*;')
NUMSPAN = re.compile(r'<span class="num">.*?</span>')
BDGSPAN = re.compile(r'<span class="bdg[^"]*">.*?</span>')
TAGS = re.compile(r'<[^>]+>')


def donor():
    html = open(DONOR, encoding='utf-8').read()
    m = PLAYER.search(html)
    if not m:
        sys.exit('the donor page has no player to copy')
    block = m.group(0)
    return block, 'pbar' in block


def targets():
    """Pages with clips and no player."""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, '**/index.html'), recursive=True)):
        d = os.path.dirname(p)
        clips = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(d, 'audio/*.mp3')))
        if not clips:
            continue
        html = open(p, encoding='utf-8', errors='replace').read()
        if '<div class="pl" id="pl"' in html:
            continue
        out.append((p, clips))
    return out


def section_title(html, sid):
    m = re.search(r'id="%s"[^>]*>(.*?)</h2>' % re.escape(sid), html, re.S)
    if not m:
        return None
    t = NUMSPAN.sub(' ', m.group(1))
    t = BDGSPAN.sub(' ', t)
    t = TAGS.sub(' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def build_map(clips, html):
    """{section: [title, parts]} from the clip names, in page order."""
    seen = {}
    for clip in clips:
        base, _, n = clip.rpartition('-')
        seen.setdefault(base, []).append(int(n))
    keys = sorted(seen, key=lambda k: (len(k), k))
    parts, titles = [], []
    for k in keys:
        t = section_title(html, k)
        if t is None:
            return None, 'no <h2> for section %s' % k
        parts.append('"%s": ["%s", %d]' % (k, t.replace('"', '\\"'), max(seen[k])))
        titles.append((k, t, max(seen[k])))
    return '{' + ', '.join(parts) + '}', titles


def main(argv):
    apply_ = '--apply' in argv
    block, needs_pbar = donor()
    rows = targets()
    if not rows:
        print('every page with clips already has a player')
        return 0
    problems = 0
    for page, clips in rows:
        rel = os.path.relpath(os.path.dirname(page), ROOT)
        html = open(page, encoding='utf-8').read()
        smap, titles = build_map(clips, html)
        if smap is None:
            print('SKIP %-42s %s' % (rel, titles))
            problems += 1
            continue
        if '</main>' not in html:
            print('SKIP %-42s no </main>' % rel)
            problems += 1
            continue
        # every section that has a clip must offer a button
        missing_h2 = [k for k, _, _ in titles if not re.search(r'id="%s"[^>]*>' % re.escape(k), html)]
        if missing_h2:
            print('SKIP %-42s no section element for %s' % (rel, missing_h2))
            problems += 1
            continue
        audiodir = '/' + rel + '/audio/'
        new_block = SRC.sub('au.src="%s"+id+"-"+n+".mp3?v=r20261223";' % audiodir, block)
        new_block = SMAP.sub(lambda m: m.group(1) + smap + m.group(2), new_block, count=1)
        if 'au.src="%s"+id+"-"+n+".mp3?v=r20261223";' % audiodir not in new_block:
            print('SKIP %-42s audio path not replaced' % rel)
            problems += 1
            continue
        out = html
        # A section that already has a listen button keeps it. This pass never looked at
        # what the page already carried, so on kings/001-narmr it gave ten sections a
        # second button next to the one the injector had put there, and both carried the
        # same data-s: one press started the clip twice and the reader saw two buttons.
        have_btn = set(re.findall(r'<button[^>]*class="[^"]*lbtn[^"]*"[^>]*data-s="([^"]+)"', html))
        kept = 0
        # one button per section, right after its <h2>
        for k, title, parts in titles:
            if k in have_btn:
                kept += 1
                continue
            btn = ('<button class="lbtn" type="button" data-s="%s" aria-label="استمع إلى قسم %s">'
                   '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15a1 1 0 001.5.86l12-7.5a1 1 0 000-1.72l-12-7.5A1 1 0 007 4.5z"/></svg>'
                   '<span>استمع لهذا القسم</span><small>صوت اصطناعي</small></button>' % (k, title))
            pat = re.compile(r'(id="%s"[^>]*>.*?</h2>)' % re.escape(k), re.S)
            m = pat.search(out)
            if not m:
                print('SKIP %-42s could not place the button for %s' % (rel, k))
                problems += 1
                out = None
                break
            out = out[:m.end(1)] + btn + out[m.end(1):]
        if out is None:
            continue
        payload = (PBAR if needs_pbar else '') + new_block
        out = out.replace('</main>', payload + '</main>', 1)
        print('%-46s %d button(s)%s: %s' % (rel, len(titles) - kept,
                                             ' (%d kept)' % kept if kept else '',
                                             ', '.join(k for k, _, _ in titles)))
        if apply_:
            open(page, 'w', encoding='utf-8').write(out)
    if problems:
        print('%d page(s) could not be handled' % problems)
        return 1
    print('%d page(s) %s' % (len(rows), 'opened' if apply_ else 'would be opened'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
