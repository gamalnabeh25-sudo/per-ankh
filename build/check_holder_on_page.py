#!/usr/bin/env python3
"""Refuse a spoken name the page does not say.

A `holder` on a data paragraph puts the person's name in front of the sentence when it
is spoken. That is honest only when the page itself names that person next to the
paragraph: the page shows each opinion in a card whose header carries the name, and the
audio then says what the page says.

If the page does not name them, the audio would report an attribution the reader cannot
see. The spoken layer would then carry something the page does not, which is the same
fault as the Sobekhotep sentence that was in the audio and not on the page.

So: every holder must be found in the text of its own page.

  python3 build/check_holder_on_page.py
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def page_text(slug):
    path = os.path.join(ROOT, 'kings', slug, 'index.html')
    if not os.path.exists(path):
        return None
    h = open(path, encoding='utf-8', errors='replace').read()
    h = re.sub(r'<(script|style).*?</\1>', ' ', h, flags=re.S)
    h = re.sub(r'<[^>]+>', ' ', h)
    return re.sub(r'\s+', ' ', h)


def main(argv):
    bad = ok = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'data/kings/*.json'))):
        if path.endswith(('index.json', 'old-kingdom.json')) or '.images.' in path:
            continue
        d = json.load(open(path, encoding='utf-8'))
        slug = os.path.basename(path)[:-5]
        holders = [(s.get('id'), q.get('holder')) for s in d.get('sections') or []
                   for q in s.get('paragraphs') or [] if q.get('holder')]
        if not holders:
            continue
        text = page_text(slug)
        if text is None:
            for sid, name in holders:
                print('FAIL %-22s %-8s no page to check «%s» against' % (slug, sid, name))
                bad += 1
            continue
        for sid, name in holders:
            if name in text:
                ok += 1
            else:
                print('FAIL %-22s %-8s holder «%s» is not named on the page' % (slug, sid, name))
                bad += 1
    print('%d holder(s) named on their page, %d not' % (ok, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
