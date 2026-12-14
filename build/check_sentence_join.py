#!/usr/bin/env python3
"""Refuse a rule that runs two sentences together and takes the join away.

A rule that strips a label also removed the full stop in front of it, so
«… وعراد. قراءة الصفحة: الآثار تثبت …» became one span with no stop in the middle.
A later rule that deletes "the sentence holding a widget word" then swallowed both
sentences at once, and real sentences disappeared from the spoken layer with no
rule saying they should: 001-narmr s7 lost «ما وُجد فعلًا», s9 lost two clauses.

So the test is a property of every rule, not of one sentence: a rule may delete a
whole sentence (its match ends on the terminator), but it may not carry one
sentence into the next and drop the boundary. Unwrapping a quotation keeps the
boundary and passes.

The pipeline is exercised exactly as gen_spoken.py runs it. gen_spoken applies
rules both as `re.sub(...)` and as `PATTERN.sub(...)`, and a guard that watched
only the first missed the very rule that caused this, so the whole `re` module it
sees is proxied and every match is inspected.

  python3 build/check_sentence_join.py
"""
import glob, importlib.util, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TERMINATORS = '.؟!'
AR = re.compile(r'[\u0621-\u064a]')
FOUND = []


def bounds(text):
    """How many Arabic sentences the text carries."""
    n = 0
    for i, ch in enumerate(text[:-1]):
        # A boundary needs a space after the stop: «ق.م» is an abbreviation, not a
        # sentence end, and counting it turned 158 dates into false alarms.
        if ch in TERMINATORS and text[i + 1].isspace() \
                and AR.match(text[i - 1] if i else '') \
                and AR.match(text[i + 1:].lstrip()[:1] or ''):
            n += 1
    return n


def crosses(matched):
    """True when a match carries an Arabic sentence into the next one."""
    return bounds(matched) > 0


def audit(rx, m, repl, string):
    """Flag a substitution that takes an Arabic sentence boundary away.

    The character before the match is part of the question: a rule whose match
    starts on the full stop («. قراءة الصفحة: ») only crosses a boundary because an
    Arabic word stands in front of that stop, outside the match.
    """
    lead = string[m.start() - 1] if m.start() else ''
    before = lead + m.group(0)
    if not crosses(before):
        return
    try:
        replacement = repl(m) if callable(repl) else m.expand(repl)
    except Exception:
        replacement = ''
    tail = string[m.end():m.end() + 20]
    if bounds(before) <= bounds(lead + replacement + tail):
        return
    # A rule that keeps the stop in front of the label is not joining anything, even
    # when nothing follows the label in this window: the stop is still there.
    stop = m.group(0)[:1] if m.group(0)[:1] in TERMINATORS else (lead if lead in TERMINATORS else '')
    if stop and stop in replacement:
        return
    FOUND.append((rx.pattern, before))


class PatternProxy:
    def __init__(self, rx):
        self.rx = rx
        self.pattern = rx.pattern

    def sub(self, repl, string, count=0):
        for m in self.rx.finditer(string):
            audit(self.rx, m, repl, string)
        return self.rx.sub(repl, string, count)

    def __getattr__(self, name):
        return getattr(self.rx, name)


class ReProxy:
    """The re module, with every substitution audited."""

    def __init__(self, real):
        self.real = real

    def compile(self, pattern, flags=0):
        return PatternProxy(self.real.compile(pattern, flags))

    def sub(self, pattern, repl, string, count=0, flags=0):
        rx = pattern if hasattr(pattern, 'finditer') else self.real.compile(pattern, flags)
        for m in rx.finditer(string):
            audit(rx, m, repl, string)
        return self.real.sub(pattern, repl, string, count, flags)

    def __getattr__(self, name):
        return getattr(self.real, name)


def main(argv):
    spec = importlib.util.spec_from_file_location('gen_spoken', os.path.join(ROOT, 'build/gen_spoken.py'))
    gs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gs)
    gs.re = ReProxy(re)
    # The rules are compiled when the module is imported, so `PATTERN.sub(...)` calls
    # hold real patterns; each one is swapped for an audited wrapper.
    wrapped = 0
    for name, val in list(vars(gs).items()):
        if isinstance(val, re.Pattern):
            setattr(gs, name, PatternProxy(val))
            wrapped += 1
    if '--verbose' in argv:
        print('auditing %d compiled rule(s)' % wrapped)
    for path in sorted(glob.glob(os.path.join(ROOT, 'data/kings/*.json'))):
        if path.endswith(('index.json', 'old-kingdom.json')) or '.images.' in path:
            continue
        d = json.load(open(path, encoding='utf-8'))
        slug = os.path.basename(path)[:-5]
        for s in d.get('sections') or []:
            if (s.get('id') or '').lower() in gs.NO_AUDIO:
                continue
            src = s.get('narration') or ' '.join(x.get('text') or '' for x in (s.get('paragraphs') or []))
            if not (src or '').strip():
                continue
            before = len(FOUND)
            gs.spoken(src)
            for pat, txt in FOUND[before:]:
                print('FAIL %-24s %-6s rule %s' % (slug, s.get('id'), pat[:60]))
                print('     crossed: %s' % txt[:120].replace('\n', ' '))
    print('%d match(es) that carry one sentence into the next' % len(FOUND))
    return 1 if FOUND else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
