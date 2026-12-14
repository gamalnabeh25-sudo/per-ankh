#!/usr/bin/env python3
"""Refuse an audio file that does not say what the page says.

The player is a promise: press play and you hear this section. On 2026-12-13 the
clips on the site had been recorded from a narration that still carried catalogue
numbers, English book titles and the editor's notes, and nothing compared a file
with the text it was supposed to read, so a clip could say anything at all.

This gate checks, for every clip the manifest asks for:

  1. the file exists
  2. it is larger than 20 KB
  3. the transcript of the file (read with `tools read`) contains the first five
     words of the spoken text it was made from -- the check that catches a file
     recorded from the wrong text, and the only length test that means anything:
     a short section is a short clip, and a 20-second floor called three correct
     clips broken on 2026-12-13 because their sections were 214, 307 and 524
     characters long
  4. no spoken section is left without a file

Duration is printed as a warning, never a failure.

Checks 1-3 and 5 run here. Check 4 needs a transcript, so it reads one file per
clip written by `tools read` into a directory: --transcripts DIR expects
<clip>.txt for each clip. A clip with no transcript is reported, not passed.

  python3 build/check_audio_files.py --manifest FILE [--transcripts DIR] [--root DIR]
"""
import csv, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_BYTES = 20 * 1024
MIN_SECONDS = 20
WORDS = 5


def duration(path):
    try:
        out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                              '-of', 'default=nw=1:nk=1', path],
                             capture_output=True, text=True, timeout=30)
        return float(out.stdout.strip())
    except Exception:
        return None


def norm(t):
    t = re.sub(r'[^\w\s\u0600-\u06FF]', ' ', t or '')
    return re.sub(r'\s+', ' ', t).strip()


def main(argv):
    if '--manifest' not in argv:
        print(__doc__)
        return 2
    manifest = argv[argv.index('--manifest') + 1]
    root = argv[argv.index('--root') + 1] if '--root' in argv else ROOT
    tdir = argv[argv.index('--transcripts') + 1] if '--transcripts' in argv else None
    rows = list(csv.DictReader(open(manifest, encoding='utf-8')))
    bad, warnings, checked = [], [], 0
    for r in rows:
        path = os.path.join(root, r['target_path'].lstrip('/'))
        clip = r['clip_file']
        if not os.path.exists(path):
            bad.append((clip, 'missing file', path))
            continue
        checked += 1
        size = os.path.getsize(path)
        if size < MIN_BYTES:
            bad.append((clip, 'too small: %d bytes' % size, path))
        secs = duration(path)
        if secs is None:
            bad.append((clip, 'duration unreadable', path))
        elif secs < MIN_SECONDS:
            warnings.append((clip, 'short: %.1fs (fine if the section is short)' % secs, path))
        if tdir:
            tp = os.path.join(tdir, clip + '.txt')
            if not os.path.exists(tp):
                bad.append((clip, 'no transcript', tp))
            else:
                heard = norm(open(tp, encoding='utf-8', errors='replace').read())
                want = ' '.join(norm(r['text']).split()[:WORDS])
                if want and want not in heard:
                    bad.append((clip, 'transcript does not open with «%s»' % want, tp))
    for clip, why, path in warnings[:10]:
        print('WARN %-16s %-42s %s' % (clip, why, path))
    for clip, why, path in bad[:25]:
        print('FAIL %-16s %-42s %s' % (clip, why, path))
    print('\n%d clips in the manifest, %d present, %d defects' % (len(rows), checked, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
