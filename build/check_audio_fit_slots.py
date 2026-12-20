#!/usr/bin/env python3
"""A section's listen button must match its clip, and the player must match the page.

Two decisions at two levels, and they are not the same decision:
  page    the player shows when at least one section has a fitting clip;
  section the button is live only where that section's own clip fits.

A clip fits when the section's text (diacritics and spaces removed) divided by the
clip's total duration falls inside BAND. The band is measured, not chosen: 348 clips
on the live site run at a median of 7.82 chars/s, quartiles 7.18-8.99.

The section's end is the next section's start, or for the last section the first of
END_MARKS. A section with no end is not a long section, it is the rest of the page:
that is how the first version of this gate read the last section of every page and
called 33 pages wrong.

    python3 build/check_audio_fit_slots.py [--root DIR] [--verbose]
"""
import glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAND = (6.0, 9.8)
END_MARKS = ('<div class="pl"', 'المراجع هذه هي المراجع', 'عن هذه الصفحة',
             'تصفح المزيد', '<footer', '</main>')
DET = r'<details class="acc[^"]*"[^>]*id="([a-z0-9]+)"'
SEC = r'<section class="panel" id="([a-z0-9]+)"'
LIVE = re.compile(r'<button class="lbtn" type="button" data-s="([a-z0-9]+)"')
PL = re.compile(r'<div class="pl" id="pl"([^>]*)>')


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                          '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip()
    return float(out) if out else 0.0


def starts(html):
    pat = DET if re.search(DET, html) else SEC
    return [(m.start(), m.group(1)) for m in re.finditer(pat, html)]


def section_text(html, st, sid):
    here = [p for p, s in st if s == sid]
    if not here:
        return ''
    i = here[0]
    nxt = [p for p, s in st if p > i]
    seg = html[i:(nxt[0] if nxt else len(html))]
    if not nxt:
        cut = [seg.find(m) for m in END_MARKS if seg.find(m) > 0]
        for m in ('<details', '<section'):
            k = seg.find(m, 1)
            if k > 0:
                cut.append(k)
        if cut:
            seg = seg[:min(cut)]
    seg = re.sub(r'<script.*?</script>', ' ', seg, flags=re.S)
    seg = re.sub(r'<sup.*?</sup>', ' ', seg, flags=re.S)
    seg = re.sub(r'<button.*?</button>', ' ', seg, flags=re.S)
    seg = re.sub(r'<div class="flag">.*?</div>', ' ', seg, flags=re.S)
    seg = re.sub(r'<section class="pal".*?</section>', ' ', seg, flags=re.S)
    seg = re.sub(r'<span class="(?:bdg|badge|num|n|vl|pa-sec-n|pa-sec-ch)[^"]*">.*?</span>', ' ', seg, flags=re.S)
    seg = re.sub(r'<i>صوت اصطناعي</i>', ' ', seg)
    lines = [l.strip() for l in re.sub(r'<[^>]+>', '\n', seg).split('\n')]
    txt = ' '.join(l for l in lines
                   if l and not l.startswith('المصدر:') and not re.fullmatch(r'[0-9]{1,2}', l)
                   and l not in ('استمع لهذا القسم', 'صوت اصطناعي', 'موثّق', 'محل خلاف', 'انتبه', 'لم يُتحقق منه'))
    txt = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670]', '', txt)
    return re.sub(r'\s+', ' ', txt).strip()


def main(argv):
    root = argv[argv.index('--root') + 1] if '--root' in argv else ROOT
    verbose = '--verbose' in argv
    pages = bad = 0
    for f in sorted(glob.glob(os.path.join(root, '*', 'index.html')) +
                    glob.glob(os.path.join(root, '*', '*', 'index.html'))):
        rel = os.path.relpath(os.path.dirname(f), root)
        if rel.startswith(('data', 'build', 'assets', 'node_modules')):
            continue
        html = open(f, encoding='utf-8').read()
        m = PL.search(html)
        if not m:
            continue
        pages += 1
        st = starts(html)
        clips = {}
        for clip in glob.glob(os.path.join(os.path.dirname(f), 'audio', '*.mp3')):
            clips.setdefault(os.path.basename(clip).rsplit('-', 1)[0], []).append(clip)
        live = set(LIVE.findall(html))
        want_live, soon = set(), []
        for sid in [s for _, s in st]:
            files = clips.get(sid)
            if not files:
                continue
            chars = len(section_text(html, st, sid).replace(' ', ''))
            secs = sum(duration(p) for p in files)
            cps = chars / secs if secs else 0
            if cps and BAND[0] <= cps <= BAND[1]:
                want_live.add(sid)
            else:
                soon.append('%s %.1f' % (sid, cps))
        problems = []
        if want_live - live:
            problems.append('no live button: %s' % ' '.join(sorted(want_live - live)))
        if live - want_live:
            problems.append('live button without a fitting clip: %s' % ' '.join(sorted(live - want_live)))
        hidden = 'hidden' in m.group(1) or 'display:none' in m.group(1)
        if want_live and hidden:
            problems.append('player hidden while %d section(s) fit' % len(want_live))
        if not want_live and not hidden:
            problems.append('player shown with nothing to play')
        if problems:
            bad += 1
            print('FAIL %-46s %s' % (rel, ' | '.join(problems)))
            if verbose:
                print('     not fitting: %s' % ', '.join(soon))
    print('\n%d pages with a player, %d disagree with their files' % (pages, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
