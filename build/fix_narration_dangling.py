#!/usr/bin/env python3
"""Remove a preposition the citation-stripping pass left behind in the narration field.

On 2026-12-13 a pass (ca03346d) removed 1,515 page citations from the narration field
of 121 king data files. Where a citation was the object of a preposition, the
preposition stayed: «عهد تحتمس الرابع في،» or «الأسرة الثالثة عشرة عند،». The written
page keeps its citations, so the page is whole; the narration is what a listener hears.

This applies the same rule the spoken generator now follows: when the thing a
preposition pointed at is gone, the preposition goes with it. Nothing else changes —
no word is added, no fact moves, and a sentence whose words are all there is not touched.

  python3 build/fix_narration_dangling.py [--check] [--show]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINGS = os.path.join(ROOT, 'data', 'kings')

# A preposition or conjunction immediately before a comma or a full stop, where what
# followed the punctuation makes clear the sentence continued without an object:
# «… في، و…», «… عند، ثم …», «… من، ومصدران …», «… عند.»
PATTERN = re.compile(
    r'\s(بـ|ب|بصيغة|ثم|عن|عند|إلى|من|في|على|حسب|وفق)\s*([،؛])(?=\s*(?:ثم|و|أو|لكن)\b|\s|$)'
    r'|\s(بـ|ب|بصيغة|ثم|عن|عند|إلى|من|في|على|حسب|وفق)\s*(?=[.؟!])'
)


def fix(text):
    # A range lost both ends at once: «وهو يمتد من إلى،» is one residue, not two.
    text = re.sub(r'\sمن\s+إلى\s*([،؛.؟!])', r'\1', text)

    def repl(m):
        word = m.group(1) or m.group(3)
        before = text[max(0, m.start() - 12):m.start()]
        # «ولا إلى من.» is a complete sentence: «إلى من» is the object, not a residue.
        if word == 'من' and re.search(r'إلى\s*$', before):
            return m.group(0)
        # «وهو يمتد من إلى،» is one residue, not two: the range lost both ends at once.
        if word == 'إلى' and re.search(r'\sمن\s*$', before):
            return re.sub(r'\sمن\s*$', '', before) and (m.group(2) if m.group(2) else '')
        return m.group(2) if m.group(2) else ''
    return PATTERN.sub(repl, text)


def main(argv):
    check = '--check' in argv
    show = '--show' in argv or check
    changed = []
    for path in sorted(glob.glob(os.path.join(KINGS, '*.json'))):
        original = open(path, encoding='utf-8').read()
        data = json.loads(original)
        if not isinstance(data, dict):
            continue
        touched = False
        for sec in data.get('sections') or []:
            if not isinstance(sec, dict):
                continue
            nar = sec.get('narration')
            if not nar:
                continue
            new = fix(nar)
            if new != nar:
                touched = True
                if show:
                    for a, b in zip(re.split(r'(?<=[،؛.؟!])\s+', nar), re.split(r'(?<=[،؛.؟!])\s+', new)):
                        if a != b:
                            print('  %s %s\n    -  %s\n    +  %s'
                                  % (os.path.basename(path), sec.get('id'), a[:150], b[:150]))
                sec['narration'] = new
        if touched:
            changed.append(os.path.basename(path))
            if not check:
                # Keep the file's own trailing-newline habit: a rewrite that adds one
                # turns a one-line change into a two-line diff on every file.
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(json.dumps(data, ensure_ascii=False, indent=2))
                    if original.endswith('\n'):
                        fh.write('\n')
    print('narration dangling: %d file(s) %s%s'
          % (len(changed), 'would change' if check else 'changed',
             (': ' + ', '.join(changed)) if changed else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
