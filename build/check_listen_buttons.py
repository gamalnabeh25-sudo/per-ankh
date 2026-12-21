#!/usr/bin/env python3
"""Gate: one listen button per section key on a page.

The player binds every `.lbtn` on the page to its own `data-s`, so two buttons carrying
the same key are two buttons that both start the same clip: the reader sees a duplicate
and hears the clip twice. kings/001-narmr shipped that way — 25 buttons for 15 sections,
because one generator never looked at what the page already had.

The count is the claim: buttons must equal distinct keys, and every button must carry a
<span> for its label (btns() rewrites that span, and a button without one threw inside
the handler and stopped the rest of the buttons updating).

Usage: check_listen_buttons.py [--root DIR] [--json]
Exit 0 when every page has one button per key, 1 otherwise.
"""
import argparse, json, os, re, sys

BTN = re.compile(r'<button\b[^>]*class="[^"]*\blbtn\b[^"]*"[^>]*>(.*?)</button>', re.S)
DS = re.compile(r'data-s="([^"]+)"')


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
        if 'data-s=' not in html:
            continue
        checked += 1
        counts, nosrp = {}, 0
        for m in BTN.finditer(html):
            k = DS.search(m.group(0))
            if not k:
                continue
            counts[k.group(1)] = counts.get(k.group(1), 0) + 1
            if '<span' not in m.group(1):
                nosrp += 1
        dup = {k: v for k, v in counts.items() if v > 1}
        total = sum(counts.values())
        if dup or nosrp:
            bad.append({'page': rel, 'buttons': total, 'keys': len(counts),
                        'duplicates': dup, 'without_span': nosrp})

    if a.json:
        print(json.dumps({'pages': checked, 'bad': len(bad), 'found': bad}, ensure_ascii=False, indent=1))
    else:
        for b in bad:
            if b['duplicates']:
                print('FAIL %s: %d button(s) for %d key(s); duplicated: %s'
                      % (b['page'], b['buttons'], b['keys'],
                         ', '.join('%s x%d' % (k, v) for k, v in sorted(b['duplicates'].items()))))
            if b['without_span']:
                print('FAIL %s: %d listen button(s) with no <span> for their label'
                      % (b['page'], b['without_span']))
        print('listen buttons: %d page(s) checked, %d with a defect' % (checked, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
