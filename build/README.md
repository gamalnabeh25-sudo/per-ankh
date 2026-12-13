# Data checks

Every check below reads `data/kings/*.json` and exits non-zero when it finds
something. Run all five before a data commit; a check that exists only as a
script somebody remembers to run is a habit, not a gate.

```
python3 build/validate_data.py        # shape, ids, citations, page folders
python3 build/check_words.py data/kings   # banned and discouraged wording
python3 build/check_narration.py      # narration is the paragraph minus apparatus
python3 build/check_brackets.py       # parentheses, guillemets and square brackets
python3 build/check_balance.py kings  # div balance on the rendered pages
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
unknown badges. A reference counts as cited from a paragraph **or a stat**; that
was the hole until 2026-12-13, when a reference cited only from a stat was
deleted as unused and its footnote was left pointing at nothing.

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

**check_balance.py** — div balance across the rendered pages.
