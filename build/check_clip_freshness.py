#!/usr/bin/env python3
"""Every clip must say what its page says.

The rule this gate enforces: a spoken change is not done until the clip that
carries it is recorded again. Without a check, a name fix lands in
data/narration/spoken/ and the old recording keeps saying the old name, and
nobody can see it by reading the tree.

How it knows what a clip says: data/narration/clip_index.json holds, for each
clip, the sha256 of the spoken text that was current at the commit that wrote
the clip. This gate recomputes the hash of the text today and names every clip
where the two differ.

What it does NOT do: it does not listen. A matching hash says the text has not
moved since the clip was written; it says nothing about whether the engine read
that text correctly. A clip whose text never changed and whose recording is
wrong will pass here and must be caught by the name map and by ear.

The hash is backfilled from git history rather than recorded at generation
time, so it is a statement about the text, not a receipt from the generator.
When a clip is recorded, its row should be rewritten with the text actually
sent; that is what turns this from a reconstruction into a record.

Exit 0 when every indexed clip is fresh. Exit 1 when any clip is stale, when a
clip or its section has gone, or when the index is missing.
"""
import hashlib
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "data", "narration", "clip_index.json")
SPOKEN_DIR = os.path.join(ROOT, "data", "narration", "spoken")


HARAKAT = set("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670")


def substance(text):
    """The text with tashkeel, punctuation and spacing removed.

    The standing rule is that the audio follows the page in information, not in
    letters: a change of diacritics or a full stop does not make a recording
    wrong. Two texts with the same substance say the same thing out loud.
    """
    out = []
    for ch in text:
        if unicodedata.combining(ch) or ch in HARAKAT:
            continue
        if unicodedata.category(ch).startswith("P"):
            continue
        out.append(ch)
    return re.sub(r"\s+", "", "".join(out))


def spoken_sections(page):
    path = os.path.join(SPOKEN_DIR, page + ".json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {s["id"]: s.get("spoken", "") for s in data.get("sections", [])}


def main():
    if not os.path.exists(INDEX):
        print("MISSING: data/narration/clip_index.json")
        return 1
    with open(INDEX, encoding="utf-8") as f:
        doc = json.load(f)
    clips = doc.get("clips", {})

    cache = {}
    fresh, stale, cosmetic, no_basis, orphan = [], [], [], [], []
    for clip, row in sorted(clips.items()):
        if not os.path.exists(os.path.join(ROOT, clip)):
            orphan.append((clip, "clip file is gone"))
            continue
        page = row["page"]
        if page not in cache:
            cache[page] = spoken_sections(page)
        sections = cache[page]
        if sections is None:
            orphan.append((clip, "no spoken file for " + page))
            continue
        if row["section"] not in sections:
            orphan.append((clip, "section %s is not in %s.json" % (row["section"], page)))
            continue
        text = sections[row["section"]]
        if not row.get("sha256"):
            no_basis.append((clip, "recorded before %s.json existed" % page))
            continue
        now = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if now == row["sha256"]:
            fresh.append(clip)
            continue
        was = row.get("chars")
        if (row.get("substance_sha256")
                and row["substance_sha256"] == hashlib.sha256(substance(text).encode("utf-8")).hexdigest()):
            cosmetic.append((clip, page, row["section"], was, len(text)))
        else:
            stale.append((clip, page, row["section"], was, len(text)))

    indexed = set(clips)
    on_disk = set()
    for base, _dirs, files in os.walk(ROOT):
        if os.sep + ".git" in base:
            continue
        for name in files:
            if name.endswith(".mp3"):
                on_disk.add(os.path.relpath(os.path.join(base, name), ROOT))
    unindexed = sorted(on_disk - indexed)

    print("clip freshness: %d indexed · %d fresh · %d stale · %d cosmetic · %d no basis · %d orphan"
          % (len(clips), len(fresh), len(stale), len(cosmetic), len(no_basis), len(orphan)))

    if stale:
        print("\nSTALE - the clip says what the page said before:")
        for clip, page, section, was, now in stale:
            print("  %-58s %s/%s  %s -> %s chars" % (clip, page, section, was, now))

    if cosmetic:
        print("\nCOSMETIC - tashkeel or punctuation only, the same words out loud:")
        for clip, page, section, was, now in cosmetic:
            print("  %-58s %s/%s  %s -> %s chars" % (clip, page, section, was, now))

    if orphan:
        print("\nORPHAN - the clip or its section is gone:")
        for clip, why in orphan:
            print("  %-58s %s" % (clip, why))

    if no_basis:
        print("\nNO BASIS - written before the page had a spoken file, so there is nothing to compare:")
        for clip, why in no_basis:
            print("  %-58s %s" % (clip, why))

    if unindexed:
        by_dir = {}
        for clip in unindexed:
            by_dir.setdefault(clip.split(os.sep)[0], []).append(clip)
        print("\nNOT INDEXED - %d clips outside the index:" % len(unindexed))
        for top in sorted(by_dir):
            print("  %-12s %d" % (top, len(by_dir[top])))
        print("  beliefs, dynasties and sites have no spoken files, so this gate cannot speak for them.")

    return 1 if (stale or orphan) else 0


if __name__ == "__main__":
    sys.exit(main())
