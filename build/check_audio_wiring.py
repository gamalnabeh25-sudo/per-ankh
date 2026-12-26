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
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The map is followed by `,$=function` on some pages and by `,au=$("au")` on others;
# matching only the first shape reported four working pages as having no map at all.
SMAP = re.compile(r'var S\s*=\s*(\{.*?\})\s*,\s*[A-Za-z_$]', re.S)
# A trailing comma before } or ] is legal in a browser and fatal to json.loads. On 2026-12-16
# eleven of the twenty-nine problems this gate printed were that comma, not a wiring fault:
# the page played, the gate could not read the map. A guard that reports its own parser's
# limits as the site's defects teaches people to ignore it, so the parse is tolerant here and
# whatever it finds on such a page is reported apart.
TRAILING = re.compile(r',\s*([}\]])')
BTN = re.compile(r'data-s="([^"]+)"')
# The section ids the page actually shows, so "has a clip" can be told apart from
# "is on the page and has a clip".
SECTION_ID = re.compile(r'<details[^>]*\bid="([^"]+)"')


STYLE_BLOCK = re.compile(r'<style[^>]*>(.*?)</style>', re.S)
HIDE_RULE = re.compile(r'([^{}]*)\{([^}]*display\s*:\s*none[^}]*)\}')


def _without_media(css):
    """Drop @media blocks: a player hidden at one width is a design choice, not a buried one."""
    out, i = [], 0
    while True:
        m = re.search(r'@media[^{]*\{', css[i:])
        if not m:
            out.append(css[i:])
            return ''.join(out)
        start, j, depth = i + m.start(), i + m.end(), 1
        while j < len(css) and depth:
            if css[j] == '{':
                depth += 1
            elif css[j] == '}':
                depth -= 1
            j += 1
        out.append(css[i:start])
        i = j


def hidden_player(html):
    """The selector of an unconditional rule that hides the player, or None.

    kings/002-hwr-aha carried <style>#pl,.pa-listen{display:none!important}</style>
    with eight clips beside it: the player was in the page and no visitor could
    reach it, and every gate passed because the markup was there.
    """
    for block in STYLE_BLOCK.finditer(html):
        css = _without_media(block.group(1))
        for rule in HIDE_RULE.finditer(css):
            sel = rule.group(1).strip()
            if '#pl' in sel or '.pa-listen' in sel:
                return sel
    return None


def pages(root):
    return sorted(p for p in glob.glob(os.path.join(root, '**/index.html'), recursive=True)
                  if '/node_modules/' not in p and '/.git/' not in p)


def read_baseline(path):
    """{page: (owner, by)} from the baseline, so an entry cannot sit there forever.

    A baseline says "this defect is allowed". It does not say "allowed for good": a line
    without an owner and a date is reported as unowned, and a line past its date stops
    approving anything. Same rule as build/known_content_diff.txt, for the same reason:
    an allowance nobody has to revisit becomes the permanent state.
    """
    if not path or not os.path.exists(path):
        return {}
    out = {}
    for line in open(path, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = [x.strip() for x in line.split('|')]
        page = parts[0]
        owner = by = ''
        for part in parts[1:]:
            if part.startswith('owner:'):
                owner = part[len('owner:'):].strip()
            elif part.startswith('by:'):
                by = part[len('by:'):].strip()
        out[page] = (owner, by)
    return out


def read_allow(path):
    """{page: (date, why)} from the expiring allowlist.

    An allowlist is not a baseline. A baseline says "this defect is allowed".
    This says "this defect is known and it has a last day": past that day the
    gate fails even if nobody touched the page, so the debt closes itself.
    """
    out = {}
    if not path or not os.path.exists(path):
        return out
    for line in open(path, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = [x.strip() for x in line.split('|')]
        page = parts[0]
        by = why = ''
        for x in parts[1:]:
            if x.startswith('by:'):
                by = x[3:].strip()
            elif x.startswith('why:'):
                why = x[4:].strip()
        if page:
            out[page] = (by, why)
    return out



def read_remaining(path):
    """[(date, count, moved)] from «# remaining: <date> <N> · moved: <text>» lines.

    An allowlist with a date is still an allowlist: if every renewal says the same thing,
    the date is a formality and the defect is permanent. The count does not have to fall
    every time — the pages may be blocked on someone else's work — but what moved since
    the last renewal has to be written down and has to be different.
    """
    out = []
    if not path or not os.path.exists(path):
        return out
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line.startswith('# remaining:'):
            continue
        body = line[len('# remaining:'):]
        moved = ''
        if 'moved:' in body:
            body, moved = body.split('moved:', 1)
            moved = moved.strip()
        parts = body.replace('\u00b7', ' ').split()
        if len(parts) >= 2 and parts[1].isdigit():
            out.append((parts[0], int(parts[1]), moved))
    return out

def check(page, root):
    """(failures, warnings, loose) for one page, as lists of sentences.

    loose is True when the page's map needed the trailing-comma tolerance to parse, so whatever
    it reports is about a page a browser reads fine.
    """
    adir = os.path.join(os.path.dirname(page), 'audio')
    if not os.path.isdir(adir):
        return [], [], False
    clips = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(adir, '*.mp3')))
    loose = False
    if not clips:
        return [], [], loose
    html = open(page, encoding='utf-8', errors='replace').read()
    # A clip on disk and no player element is the one fault every other check here can miss:
    # on 2026-12-20 three site pages were rebuilt from their data and came back with eleven,
    # seven and seven clips, no map and no <audio id="au">, and this gate passed them because
    # it compared clips with the map and never asked whether a player was on the page at all.
    if 'id="au"' not in html:
        return ['%d clip(s) on disk and no player element (id="au"): the page cannot play them'
                % len(clips)], [], loose
    hidden = hidden_player(html)
    if hidden:
        return ['%d clip(s) beside a player hidden by a rule (%s): the clips are in the page and '
                'no visitor can reach them' % (len(clips), hidden)], [], loose
    m = SMAP.search(html)
    if not m:
        return ['%d clip(s) and no player map: nothing can play them' % len(clips)], [], loose
    try:
        smap = json.loads(m.group(1))
    except Exception:
        try:
            smap = json.loads(TRAILING.sub(r'\1', m.group(1)))
            loose = True
        except Exception as e:
            return ['player map is not valid JSON: %s' % e], [], False
    counts = {k: int(v[1]) for k, v in smap.items() if isinstance(v, list) and len(v) > 1}
    buttons = set(BTN.findall(html))
    sections = set(SECTION_ID.findall(html))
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
    # A section the page shows, a clip on disk, a map entry that names it, and no button:
    # the reader sees the section and cannot hear it. On 2026-12-26 this state held on seven
    # pages and eighteen clips (nine of them 019's «آراء العلماء كاملة») and this gate was
    # green, because it compared clips with the map and buttons with clips, and never asked
    # whether a section that has both also has a way to play it. A gate that checks two pairs
    # of a three-way relation passes the third one broken.
    for k in sorted(counts):
        if '%s-1' % k in clips and k not in buttons and k in sections:
            fails.append('section "%s" is on the page with %d clip(s) on disk and no button: '
                         'the reader sees the section and cannot hear it' % (k, counts[k]))
    for k in sorted(counts):
        if '%s-1' % k not in clips and k not in buttons:
            warns.append('map entry "%s" has no clip and no button' % k)
    return fails, warns, loose


def main(argv):
    root = ROOT
    if '--root' in argv:
        root = argv[argv.index('--root') + 1]
    baseline = read_baseline(argv[argv.index('--baseline') + 1] if '--baseline' in argv else None)
    allow_path = argv[argv.index('--allow') + 1] if '--allow' in argv else os.path.join(ROOT, 'build', 'known_audio_wiring_allow.txt')
    allow = read_allow(allow_path)
    today = date.today().isoformat()
    expired = 0
    seen, fails, warns, loose_fails, loose_pages = set(), 0, 0, 0, set()
    examined = 0
    loose_fail_pages = set()
    for p in pages(root):
        rel = os.path.relpath(os.path.dirname(p), root)
        adir = os.path.join(os.path.dirname(p), 'audio')
        if os.path.isdir(adir) and glob.glob(os.path.join(adir, '*.mp3')):
            examined += 1
        f, w, loose = check(p, root)
        if not f and not w:
            continue
        known = rel in baseline
        if known:
            owner, by = baseline[rel]
            if not owner or not by:
                print('BASELINE UNOWNED %-34s needs | owner: <id> | by: YYYY-MM-DD' % rel)
            elif by < today:
                print('BASELINE EXPIRED %-34s by: %s  owner: %s' % (rel, by, owner))
                known = False
        seen.add(rel)
        if loose:
            loose_pages.add(rel)
        for msg in f:
            if loose:
                print('FAIL* %-42s %s  [map has a trailing comma: a browser reads it, json.loads does not]'
                      % (rel, msg))
                loose_fails += 1
                loose_fail_pages.add(rel)
                continue
            if known:
                print('KNOWN %-42s %s' % (rel, msg))
                continue
            if rel in allow:
                by, why = allow[rel]
                if by and by >= today:
                    print('ALLOWED %-40s %s  [by: %s]' % (rel, msg, by))
                    continue
                print('EXPIRED %-40s %s  [was allowed by: %s, today %s]' % (rel, msg, by or '(none)', today))
                expired += 1
            print('FAIL  %-42s %s' % (rel, msg))
            fails += 1
        for msg in w:
            print('WARN  %-42s %s' % (rel, msg))
            warns += 1
    for gone in sorted(set(baseline) - seen):
        print('FIXED %-42s no longer has a wiring problem, remove it from the baseline' % gone)
    print('examined %d page(s) with a clip on disk' % examined)
    print('%d real problem(s), %d of them on %d page(s) whose map also has a trailing comma; '
          '%d page(s) needed the trailing-comma tolerance just to be read; '
          '%d warning(s), %d baselined page(s)'
          % (fails + loose_fails, loose_fails, len(loose_fail_pages), len(loose_pages), warns,
             len(set(baseline) & seen)))
    if allow:
        still = sum(1 for k, (by, _) in allow.items() if by and by >= today)
        print('allowlist: %d page(s) still allowed, %d expired today' % (still, expired))
        series = read_remaining(allow_path)
        if series:
            print('remaining recorded: ' + ' -> '.join('%s %d' % (d, n) for d, n, _ in series))
            same = [b for a, b in zip(series, series[1:]) if a[2] and a[2] == b[2]]
            if same:
                print('FAIL a renewal repeats what the one before it said: %r' % same[0][2][:80])
                fails += 1
            silent = [x for x in series[1:] if not x[2]]
            if silent:
                print('FAIL a renewal says nothing about what moved: %s' % silent[0][0])
                fails += 1
            last = series[-1][1]
            if last != still:
                print('FAIL the last recorded count is %d, the allowlist still allows %d'
                      % (last, still))
                fails += 1
    if '--report' in argv:
        print('report mode: nothing above stops a publish')
        return 0
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
