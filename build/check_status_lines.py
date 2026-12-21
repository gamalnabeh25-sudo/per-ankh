#!/usr/bin/env python3
"""Gate: no king page tells the visitor its pictures or audio are still coming.

Two sentences used to sit in every page's «عن هذه الصفحة» block:
  «صور هذه الصفحة أماكن حجز مؤقتة …»  and  «التعليق الصوتي قيد الإعداد.»
They were true when written and stopped being true page by page: a page with
eleven pictures on it still said the pictures were placeholders. A sweep removed
them from 106 pages, and two patch rounds later fifteen pages still carried them
because the sweep skipped the files that were dirty in the tree.

Every gate we had measured content and structure, so none of them could see a
sentence come back. This one reads the page's own words.

Usage: check_status_lines.py [--root DIR] [--json]
Exit 0 when no page carries either sentence, 1 when any page does.
"""
import argparse, json, os, re, sys

SENTENCES = [
    ("pictures", "صور هذه الصفحة أماكن حجز مؤقتة"),
    ("audio", "التعليق الصوتي قيد الإعداد"),
]
PAGE = re.compile(r"^kings/[^/]+/index\.html$")


def pages(root):
    """Every king page under kings/, including nested ones (kings/019-khwfw/interior/).
    The bare kings/index.html landing page is not a king page and is skipped."""
    kdir = os.path.join(root, "kings")
    if not os.path.isdir(kdir):
        print("FAIL: no kings/ under %s" % root)
        return []
    out = []
    for dirpath, dirnames, filenames in os.walk(kdir):
        dirnames.sort()
        if dirpath != kdir and "index.html" in filenames:
            p = os.path.join(dirpath, "index.html")
            out.append((os.path.relpath(p, root), p))
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    found = []
    all_pages = pages(a.root)
    for rel, path in all_pages:
        with open(path, encoding="utf-8", errors="replace") as f:
            body = f.read()
        hits = [name for name, text in SENTENCES if text in body]
        if hits:
            found.append({"page": rel, "says": hits})

    if a.json:
        print(json.dumps({"pages": len(all_pages), "carrying": len(found), "found": found},
                         ensure_ascii=False, indent=1))
    else:
        for f in found:
            print("FAIL %s  says: %s" % (f["page"], "+".join(f["says"])))
        print("status lines: %d page(s) of %d still tell the visitor pictures/audio are coming"
              % (len(found), len(all_pages)))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
