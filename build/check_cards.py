#!/usr/bin/env python3
"""Card gate: every section card must say what its page says, and the page must
say what the data says.

A card is a JPEG with its section number and title burned in, so it cannot fail
loudly: a stale card keeps rendering the old number and nobody notices. This
gate reads the record the card was generated from (`build/cards-manifest.json`,
written by the card renderer) and checks three links of the chain:

  1. card -> page   the number and title in the manifest equal the ones the page
                    prints beside the same image (pa-sec-n / pa-sec-t).
  2. card -> file   the bytes of the four banner files still hash to the manifest.
  3. page -> data   for a section that exists in the data file, the page's number
                    (counting as build/render_king.py counts: every section but
                    `voices`) and title equal the data's.

Images with no manifest entry are real photographs and are skipped.

Exit 1 on any failure. Warnings (a manifest entry no page uses) do not fail.
"""
import datetime
import hashlib, json, os, re, sys

from number_normalization import normalize_numbers
import card_numeral

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "build", "cards-manifest.json")
SPAN_N = (r'class="pa-sec-n"[^>]*>([^<]*)<', r'class="n"[^>]*>([^<]*)<')
SPAN_T = (r'class="pa-sec-t"[^>]*>(.*?)</span>', r'class="t"[^>]*>(.*?)</span>')


def same_number(expected, actual):
    # The value and any suffix must agree. A missing or malformed number is not equal.
    if not isinstance(expected, str) or not isinstance(actual, str):
        return False
    left, right = normalize_numbers(expected), normalize_numbers(actual)
    return bool(left[1]) and left == right


def page_rows(root):
    """(slug, section id, banner, number, title) for every banner a page carries."""
    rows = []
    for dirpath, dirnames, filenames in os.walk(os.path.join(root, "kings")):
        if "index.html" not in filenames:
            continue
        slug = os.path.basename(dirpath)
        t = open(os.path.join(dirpath, "index.html"), encoding="utf-8").read()
        for m in re.finditer(r'<details[^>]*id="([^"]*)"[^>]*>.*?</summary>', t, re.S):
            blk = m.group(0)
            b = re.search(r'src="banners/(b\d+)\.jpg', blk)
            if not b:
                continue
            num = title = None
            for rx in SPAN_N:
                mm = re.search(rx, blk)
                if mm:
                    num = mm.group(1).strip()
                    break
            for rx in SPAN_T:
                mm = re.search(rx, blk, re.S)
                if mm:
                    title = re.sub("<[^>]+>", "", mm.group(1)).strip()
                    break
            rows.append((slug, m.group(1), b.group(1), num, title))
    return rows


def data_sections(root, slug):
    p = os.path.join(root, "data", "kings", "%s.json" % slug)
    if not os.path.exists(p):
        return None, None
    d = json.load(open(p, encoding="utf-8"))
    body = [s for s in d.get("sections", []) if s.get("id") != "voices"]
    return {s["id"]: (str(i + 1), s.get("title", "").strip()) for i, s in enumerate(body)}, set(s["id"] for s in d.get("sections", []))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = ROOT
    if "--root" in sys.argv:
        root = sys.argv[sys.argv.index("--root") + 1]
    if not os.path.exists(MANIFEST):
        print("FAIL: no %s" % MANIFEST)
        return 1
    man = json.load(open(MANIFEST, encoding="utf-8"))["cards"]
    # A card whose number the page has moved past is a defect, unless the line is written
    # down with an owner and a day: build/known_card_defects.txt,
    #   <card key> | owner: <id> | by: YYYY-MM-DD | why: <text>
    # The line expires on its own, and a line whose card matches the page again is STALE
    # and fails, so the list cannot outlive its reason.
    known = {}
    kpath = os.path.join(ROOT, 'build', 'known_card_defects.txt')
    if os.path.isfile(kpath):
        for line in open(kpath, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            cells = [c.strip() for c in line.split('|')]
            due = ''
            for c in cells[1:]:
                if c.startswith('by:'):
                    due = c[3:].strip()
            key = cells[0]
            if key.startswith('[') and ']' in key:
                key = key.split(']', 1)[1].strip()
            known[key] = due
    today = datetime.date.today().isoformat()
    used = set()
    # Cards whose printed number is wrong and cannot be repainted yet. Same shape as the debt
    # lines above: a line with an owner and a day, expiring on its own, and STALE if the card
    # reads correctly again.
    known_numeral = {}
    npath = os.path.join(ROOT, 'build', 'known_card_numeral_defects.txt')
    if os.path.isfile(npath):
        for line in open(npath, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            cells = [c.strip() for c in line.split('|')]
            due = ''
            for c in cells[1:]:
                if c.startswith('by:'):
                    due = c[3:].strip()
            key = cells[0]
            if key.startswith('[') and ']' in key:
                key = key.split(']', 1)[1].strip()
            known_numeral[key] = due
    used_numeral = set()
    read_count = 0
    rows = page_rows(root)
    fails = []
    cards = 0
    photos = 0
    seen = set()
    for slug, sid, banner, num, title in rows:
        key = "kings/%s/banners/%s" % (slug, banner)
        seen.add(key)
        entry = man.get(key)
        if entry is None:
            photos += 1
            continue
        cards += 1
        if not same_number(entry["n"], num) or entry["t"] != title:
            due = known.get(key)
            if due and due >= today:
                used.add(key)
                print("KNOWN %s card(%s, %s) page(%s, %s) until %s"
                      % (key, entry["n"], entry["t"], num, title, due))
            else:
                fails.append("card != page  %s  card(%s, %s)  page(%s, %s)"
                             % (key, entry["n"], entry["t"], num, title))
        for name, want in entry["sha"].items():
            p = os.path.join(root, "kings", slug, "banners", name)
            if not os.path.exists(p):
                fails.append("missing file  %s" % p)
            elif sha(p) != want:
                fails.append("file changed  kings/%s/banners/%s" % (slug, name))
        # the card's own pixels: what it prints, not what the manifest was told
        printed, conf = card_numeral.read(os.path.join(root, 'kings', slug, 'banners', banner + '.jpg'))
        read_count += 1
        if printed is None:
            fails.append('card unreadable  %s  no numeral found in the band' % key)
        elif not same_number(printed, num):
            due = known_numeral.get(key)
            if due and due >= today:
                used_numeral.add(key)
                print('KNOWN numeral %s prints %s, page %s until %s' % (key, printed, num, due))
            else:
                fails.append('card prints %s, page %s  %s' % (printed, num, key))
        sec, ids = data_sections(root, slug)
        if sec is not None and sid in sec:
            dn, dt = sec[sid]
            if not same_number(dn, num) or dt != title:
                fails.append("page != data  %s %s  page(%s, %s)  data(%s, %s)"
                             % (slug, sid, num, title, dn, dt))
    for key in sorted(known_numeral):
        if key not in used_numeral:
            fails.append('STALE numeral line %s: the card now reads its page number, drop the line' % key)
    for key in sorted(known):
        if key not in used:
            fails.append("STALE %s listed in known_card_defects.txt but the card matches the page: drop the line" % key)
    dead = sorted(set(man) - seen)
    print("cards checked: %d, photographs skipped: %d, unused manifest entries: %d"
          % (cards, photos, len(dead)))
    print("card numerals read from pixels: %d of %d cards" % (read_count, cards))
    for d in dead[:5]:
        print("WARN unused: %s" % d)
    for f in fails[:40]:
        print("FAIL %s" % f)
    if len(fails) > 40:
        print("... %d more" % (len(fails) - 40))
    print("FAIL: %d" % len(fails) if fails else "cards OK")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
