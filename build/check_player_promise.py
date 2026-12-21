#!/usr/bin/env python3
"""Gate: the player never tells the reader a file is missing when it is not.

`au.play()` returns a promise, and it rejects for reasons that have nothing to do with
the file: the browser blocked playback, or the media had not loaded yet (the player uses
preload="none", so the first press starts the fetch). The page caught that rejection and
showed «تعذر تحميل الملف الصوتي» — a claim about a file that returns 200 and plays.

The rule this gate enforces: the load-failure line is shown only when the media element
itself reports an error (au.error), and the sentence that accuses the file is gone.

Usage: check_player_promise.py [--root DIR] [--json]
Exit 0 when no page breaks the rule, 1 otherwise.
"""
import argparse, json, os, re, sys

ACCUSING = 'تعذر تحميل الملف'
REVEAL = re.compile(r'\$?\("?er"?\)\.hidden\s*=\s*false')
GUARD = 'au.error'


def pages(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith('.') and d not in ('node_modules', 'build', 'data', 'assets'))
        if 'index.html' in filenames:
            out.append(os.path.join(dirpath, 'index.html'))
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    bad = []
    checked = 0
    for path in pages(a.root):
        rel = os.path.relpath(path, a.root)
        with open(path, encoding='utf-8', errors='replace') as f:
            html = f.read()
        if 'id="au"' not in html:
            continue
        checked += 1
        problems = []
        if ACCUSING in html:
            problems.append('says the file failed to load')
        for m in REVEAL.finditer(html):
            window = html[max(0, m.start() - 80):m.start()]
            if GUARD not in window:
                problems.append('shows the error line without au.error: ...%s'
                                % html[max(0, m.start() - 40):m.end()].replace('\n', ' '))
                break
        if problems:
            bad.append({'page': rel, 'problems': problems})

    # The account chip shows the avatar image alone. When that image fails, the chip kept
    # .has-av (7px padding, line-height 0) and painted an empty square next to the menu.
    # The chip's own handler has to undo the class and put the gold «حسابي» back.
    auth = os.path.join(a.root, 'assets', 'pa-auth.js')
    if os.path.exists(auth):
        with open(auth, encoding='utf-8', errors='replace') as f:
            js = f.read()
        for m in re.finditer(r"className\s*=\s*'acc-av'", js):
            window = js[m.end():m.end() + 600]
            if 'onerror' not in window:
                bad.append({'page': 'assets/pa-auth.js',
                            'problems': ['avatar image has no onerror fallback']})
                break
            if "remove('has-av')" not in window and 'remove("has-av")' not in window:
                bad.append({'page': 'assets/pa-auth.js',
                            'problems': ['avatar onerror does not clear .has-av, so a failed image leaves an empty square']})
                break

    if a.json:
        print(json.dumps({'pages': checked, 'bad': len(bad), 'found': bad}, ensure_ascii=False, indent=1))
    else:
        for b in bad:
            print('FAIL %s: %s' % (b['page'], '; '.join(b['problems'])))
        print('player promise: %d page(s) checked, %d with a defect' % (checked, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
