# Data checks

Every check below reads `data/kings/*.json` and exits non-zero when it finds
something. Run all five before a data commit; a check that exists only as a
script somebody remembers to run is a habit, not a gate.

```
python3 build/validate_data.py        # shape, ids, citations, page folders
python3 build/check_words.py data/kings   # banned and discouraged wording
python3 build/check_narration.py      # narration is the paragraph minus apparatus
python3 build/check_brackets.py       # parentheses, guillemets and square brackets
python3 build/check_pages.py kings    # structure and div balance on the rendered pages
```

`build/test_validate_data.py`, `build/check_narration.py --self-test` and
`build/check_brackets.py --self-test` build the failures on purpose. Run them
after touching a check: a guard whose failure path is unreachable reads exactly
like a guard that passes.

## What each one catches

**validate_data.py** — schema key, a page directory for every slug, fewer than
three references without a section that states the sourcing status, reference
ids that are not 1..n, references that are listed but never cited, citations to
an id that does not exist, empty paragraphs, player text inside a paragraph,
unknown badges. A reference counts as cited from **anywhere the document carries a
`refs` key**, found by walking the file rather than by naming the two places in
use; that was the hole until 2026-12-13, when a reference cited only from a stat
was deleted as unused and its footnote was left pointing at nothing. Two more
guards came out of the same defect. Every key a file, section, paragraph, stat
and reference may carry is declared in the script, and an undeclared key is an
error: a citation-bearing field nobody declared cannot be validated, so it must
not be able to appear quietly. And a reference cited only from a stat gets a
warning, because the renderer draws a stat as label and value with no footnote
marker, so that citation reaches the reader nowhere.

Probe all three after touching the collector. A section-level `refs` key and a
paragraph-level `sources` key must both fail as unknown keys, and a stat-only
reference must warn; the script catches them on files built from a known-good
file with one field moved, which is what `test_validate_data.py` does.

**check_words.py** — the owner's banned wording, in paragraphs, narration and
references. Its patterns must be probed with a known-bad string, because a
pattern that is too narrow reports zero and is worse than no check.

**check_narration.py** — the audio script is the page's text with the inline
apparatus removed and nothing else changed: strip the parentheticals from each
paragraph and it has to appear in the section's narration. Source names stay,
because they are part of the sentence. Reports rather than fails, since a
paragraph is sometimes left out of the narration on purpose.

**check_brackets.py** — «», () and [] have to balance in paragraph text and in
narration. «أ)» and «ب)» are read as list punctuation, not as unmatched closes.

**check_pages.py** — structure and div balance across the rendered pages. The README
named this one check_balance.py until 2026-12-13, and the script it named did not
exist in the tree: a documented check that cannot be run reads like a check that
passed.

**check_site.py** — the same four checks for every page that is not a king page:
body text present, structural tags balanced, the owner's banned words, and no
claim of documented measurements without a source on the page. The king pages
have their own gate; everything else - the home page first among them - had none.

It runs on the tree and on the live site, and the two answer different questions.
On the tree it stops a defect before it ships. On the live site it catches what
shipped anyway, from someone else or from a page that slipped past the gate:

```
python3 build/check_site.py                 # the tree
python3 build/check_site.py --live          # every URL in the live sitemap
python3 build/check_site.py --live --limit 5
```

Keep it to four checks. A gate that checks everything checks nothing seriously,
and a gate that reports a defect it invented teaches people to ignore it - the
first run of the tag check reported 48 pages because it demanded an end tag for
every `<p>`, and the count it reports now is a count of opening and closing tags
that cannot be invented.
