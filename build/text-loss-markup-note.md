# check_text_loss counts interface markup as sentences

**Recorded 20 Dec 2026, not fixed yet.**

`check_text_loss.py` strips tags and splits on sentence ends, so a section heading, a
badge label and a button label that sit next to each other in the markup arrive as one
"sentence":

    «4ما لا نعرفهلم يُتحقق منه»
    «استمع لهذا القسمصوت اصطناعيلم يُتحقق منهلا نقرأ في المقتطف مدة حكمه ولا حروبه ولا قبره»

The second is a real sentence with a badge prefix glued on; the first is nothing but
interface. On the 123 removals recorded in `known_text_removals.txt`, 56 are interface
only and 67 carry meaning. Both are recorded, because the gate asks for a line per
removal it reports — but the number quoted to anyone must be the 67, and the file marks
the interface lines with `ui: interface`.

The fix belongs in the gate: take the block text (a paragraph, a list item), not the
whole section, and drop the elements that are furniture (`.bdg`, `.lbtn`, `.pa-sec-n`,
`.pa-sec-t`, `.kp-n`, `.kp-t`, `button`, `sup`). Until then the count of "removed
sentences" overstates by the interface lines, and a counter that overstates gets
ignored.
