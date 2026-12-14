#!/usr/bin/env python3
"""Refuse a clip no player can reach, and a button that plays nothing.

A page's player is driven by the map `var S={...}` in its own HTML: a button with
`data-s="s4"` calls `load("s4", n)` and builds `/kings/<slug>/audio/s4-<n>.mp3`,
where n runs from 1 to `S["s4"][1]`.

On 2026-12-13 two clips (kings/001-narmr/audio/s4-2.mp3 and views-2.mp3) were put
in place while that map still said one part for both sections, so the second part
of each section could not be played at all and nothing noticed: the audio gate
checked the files, the page gates checked the HTML, and no gate compared the two.
This is that comparison.

  FAIL  a clip sits on disk that no player can reach (no map, or a part past the count)
  FAIL  a rendered button names a section with no clip
  WARN  a map entry with no clip whose button is not on the page (the page simply
        does not offer that section; reported so it stays visible, not a 404)

Known pages are listed in --baseline, one path per line, the same way
check_head_integrity.py keeps its list: a page there is reported as KNOWN and
does not fail the run, and a page that stops being broken is reported too.

  python3 build/check_audio_wiring.py [--baseline FILE] [--root DIR]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The map is followed by `,$=function` on some pages and by `,au=$("au")` on others;
# matching only the first shape reported four working pages as having no map at all.
SMAP = re.compile(r'var S\s*=\s*(\{.*?\})\s*,\s*[A-Za-z_$]', re.S)
BTN = re.compile(r'data-s="([^"]+)"')


def pages(root):
    return sorted(p for p in glob.glob(os.path.join(root, '**/index.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def read_baseline(path):
    if not path or not os.path.exists(path):
        return set()
    out = set()
    for line in open(path, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if line:
            out.add(line)
    return out


def check(page, root):
    """(failures, warnings) for one page, as lists of sentences."""
    adir = os.path.join(os.path.dirname(page), 'audio')
    if not os.path.isdir(adir):
        return [], []
    clips = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(adir, '*.mp3')))
    if not clips:
        return [], []
    html = open(page, encoding='utf-8', errors='replace').read()
    m = SMAP.search(html)
    if not m:
        return ['%d clip(s) and no player map: nothing can play them' % len(clips)], []
    try:
        smap = json.loads(m.group(1))
    except Exception as e:
        return ['player map is not valid JSON: %s' % e], []
    counts = {k: int(v[1]) for k, v in smap.items() if isinstance(v, list) and len(v) > 1}
    buttons = set(BTN.findall(html))
    fails, warns = [], []
    for clip in clips:
        base, _, n = clip.rpartition('-')
        if not base or not n.isdigit():
            fails.append('clip %s is not <section>-<part>.mp3' % clip)
        elif base not in counts:
            fails.append('clip %s: the player map has no section "%s"' % (clip, base))
        elif not 1 <= int(n) <= counts[base]:
            fails.append('clip %s: the player map says "%s" has %d part(s)'
                         % (clip, base, counts[base]))
    for b in sorted(buttons):
        if '%s-1' % b not in clips:
            fails.append('button "%s" has no clip %s-1.mp3' % (b, b))
    for k in sorted(counts):
        if '%s-1' % k not in clips and k not in buttons:
            warns.append('map entry "%s" has no clip and no button' % k)
    return fails, warns


def main(argv):
    root = ROOT
    if '--root' in argv:
        root = argv[argv.index('--root') + 1]
    baseline = read_baseline(argv[argv.index('--baseline') + 1] if '--baseline' in argv else None)
    seen, fails, warns = set(), 0, 0
    for p in pages(root):
        rel = os.path.relpath(os.path.dirname(p), root)
        f, w = check(p, root)
        if not f and not w:
            continue
        known = rel in baseline
        seen.add(rel)
        for msg in f:
            print('%s %-42s %s' % ('KNOWN' if known else 'FAIL ', rel, msg))
            fails += 0 if known else 1
        for msg in w:
            print('WARN  %-42s %s' % (rel, msg))
            warns += 1
    for gone in sorted(baseline - seen):
        print('FIXED %-42s no longer has a wiring problem, remove it from the baseline' % gone)
    print('%d problem(s), %d warning(s), %d baselined page(s)'
          % (fails, warns, len(baseline & seen)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
