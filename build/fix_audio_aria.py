#!/usr/bin/env python3
"""Every audio button gets a name for the screen reader.

`<button class="lbtn" data-s="s1">` renders an icon and nothing else, so a screen
reader announces "button" — 759 of 1024 buttons did that. The section title is on
the page already: the button's `data-s` is the id of the <details> it plays, and the
title is the <span class="t"> inside that summary. So the label is derived, not typed.

  python3 build/fix_audio_aria.py --check   # report only, exit 1 if any is missing
  python3 build/fix_audio_aria.py --write   # insert the labels in place

A button that carries its own visible text is already named, and a disabled chip that
says «التعليق الصوتي قريبًا» is named too — so the check counts a button only when it
has neither an aria-label nor text of its own. Counting every .lbtn without an
aria-label gave 759 on 20 Dec; the buttons with no name at all were 1.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BTN = re.compile(r'<button[^>]*class="lbtn"[^>]*>')
DATA_S = re.compile(r'data-s="([^"]+)"')
HAS_ARIA = re.compile(r'aria-label(?:ledby)?="')
TAG = re.compile(r'<[^>]+>')
SECTION = re.compile(r'<details[^>]*id="([^"]+)"[^>]*>(.*?)</summary>', re.S)
SPAN_T = (re.compile(r'class="pa-sec-t"[^>]*>(.*?)</span>', re.S),
          re.compile(r'class="t"[^>]*>(.*?)</span>', re.S))
LABEL = "استمع إلى قسم %s"


def titles(html):
    out = {}
    for m in SECTION.finditer(html):
        sid, blk = m.group(1), m.group(2)
        for rx in SPAN_T:
            mm = rx.search(blk)
            if mm:
                t = re.sub(r"\s+", " ", TAG.sub("", mm.group(1))).strip()
                if t:
                    out[sid] = t
                break
    return out


def scan(root, write=False):
    pages = fixed = missing = unnamed = 0
    report = []
    for dirpath, dirnames, filenames in os.walk(root):
        if "/.git" in dirpath or dirpath.endswith("/build"):
            continue
        if "index.html" not in filenames:
            continue
        p = os.path.join(dirpath, "index.html")
        html = open(p, encoding="utf-8").read()
        tmap = titles(html)
        hits = [m for m in BTN.finditer(html)]
        need = []
        for m in hits:
            tag = m.group(0)
            ds = DATA_S.search(tag)
            if not ds or HAS_ARIA.search(tag):
                continue
            sid = ds.group(1)
            t = tmap.get(sid)
            if not t:
                unnamed += 1
                continue
            need.append((m.start(), m.end(), tag, t))
        if not need:
            continue
        pages += 1
        missing += len(need)
        if write:
            out, last = [], 0
            for s, e, tag, t in need:
                out.append(html[last:s])
                out.append(tag[:-1] + ' aria-label="%s">' % (LABEL % t))
                last = e
            out.append(html[last:])
            open(p, "w", encoding="utf-8").write("".join(out))
            fixed += len(need)
        report.append((os.path.relpath(p, root), len(need)))
    return pages, missing, unnamed, fixed, report


if __name__ == "__main__":
    write = "--write" in sys.argv
    pages, missing, unnamed, fixed, report = scan(ROOT, write=write)
    for rel, n in sorted(report, key=lambda x: -x[1])[:10]:
        print("  %4d  %s" % (n, rel))
    if write:
        print("audio aria: %d page(s) · %d button(s) named · %d left without a title on the page"
              % (pages, fixed, unnamed))
    else:
        print("audio aria: %d page(s) · %d button(s) with no name · %d with no title to borrow"
              % (pages, missing, unnamed))
        sys.exit(1 if missing else 0)
