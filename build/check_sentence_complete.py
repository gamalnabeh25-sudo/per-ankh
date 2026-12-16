#!/usr/bin/env python3
"""Fail a spoken sentence that cannot be read aloud, before anyone records it.

Counting sentences was not enough: on 2026-12-13 the count held while the sentences
stopped being sentences. The owner read the nine 001-narmr texts and every one of
them carried a broken sentence -- «وتصفه الموسوعة البريطانية بـ.», «موقع موقع»,
«ثم.» alone, «.:» with nothing in front of it, «يذكر أن» with the name removed, and
sentences about the work instead of the subject.

The rules live in build/sentence_rules.py, shared with the generator, which drops a
sentence that fails them.

  python3 build/check_sentence_complete.py                 # the whole spoken layer
  python3 build/check_sentence_complete.py --csv FILE      # every text cell of a CSV
  python3 build/check_sentence_complete.py --dir PATH      # spoken JSON files in PATH
"""
import csv, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from sentence_rules import problems, split_sentences, section_problems  # noqa: E402
from baseline_ladder import load, report

SPOKEN = os.path.join(ROOT, 'data/narration/spoken')


CONTINUATION = ('ويذكر', 'وتذكر', 'ويقول', 'وتقول', 'ويرى', 'وترى', 'وينقل', 'وتنقل')


def check_text(label, text, bad):
    """Check each sentence, and let a «و» continuation inherit the one before it.

    Arabic continues an attributed report with «ويقول إن …», and that is not a report
    with no reporter: the name is in the sentence before. 189 of the 193 reports the
    guard first flagged were exactly that shape, so a continuation whose previous
    sentence is fine passes, and one whose previous sentence has no speaker does not.
    """
    previous_ok = False
    sentences = split_sentences(text)
    # The quotation is judged over the section, not the sentence: a quoted passage opens in
    # one sentence and closes in the next, and the script is read as a whole section.
    for index, reason in section_problems(sentences):
        bad.append((label, reason, sentences[index] if index is not None else ' '.join(sentences)[:120]))
    for sentence in sentences:
        why = problems(sentence, check_quotes=False)
        if why and why[0].startswith('a report with no speaker') and sentence.startswith(CONTINUATION) and previous_ok:
            why = why[1:]
        previous_ok = not any(w.startswith('a report with no speaker') for w in why)
        for w in why:
            bad.append((label, w, sentence))
            break


def main(argv):
    bad, checked = [], 0
    if '--csv' in argv:
        path = argv[argv.index('--csv') + 1]
        rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
        for r in rows:
            checked += 1
            check_text(r.get('clip_file') or '?', r.get('text') or '', bad)
        what = '%d text(s) in %s' % (checked, os.path.basename(path))
    else:
        folder = argv[argv.index('--dir') + 1] if '--dir' in argv else SPOKEN
        for path in sorted(glob.glob(os.path.join(folder, '*.json'))):
            slug = os.path.basename(path)[:-5]
            d = json.load(open(path, encoding='utf-8'))
            for s in d.get('sections') or []:
                checked += 1
                check_text('%s/%s' % (slug, s.get('id')), s.get('spoken') or '', bad)
        what = '%d section(s) in %s' % (checked, os.path.relpath(folder, ROOT))
    for label, why, sentence in bad:
        print('FAIL\t%s\t%s\t%s' % (label, why, sentence[:200]))
    print('%s, %d sentence(s) unfit to record' % (what, len(bad)))
    baseline = None
    for a in argv:
        if a.startswith('--baseline='):
            baseline = a.split('=', 1)[1]
    if '--baseline' in argv:
        i = argv.index('--baseline')
        baseline = argv[i + 1] if i + 1 < len(argv) else None
    if baseline:
        known, expired = load(baseline, '--strict-baseline' in argv)
        return report(known, [0] * len(known), [(l, w) for l, w, _ in bad], expired,
                      'sentence_complete', '--strict-baseline' in argv, '%s | %s')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
