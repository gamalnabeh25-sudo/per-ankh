#!/usr/bin/env python3
"""Report a data paragraph that reports an opinion and does not name who holds it.

A paragraph like «يقول إن المؤرخين مختلفون …» reads as a report with no reporter when
it is spoken. The data can carry `holder` for those paragraphs, and the spoken layer
puts the name in front of the sentence.

This is a WARNING, not a failure. A first version of it failed the build on 324
paragraphs, and most of those name the person inside the sentence itself («يقول سليم
حسن إن …»), so the field is a convenience, not the only way a name can be there. A
guard that stops a push on 324 false cases is worse than no guard. It turns into a
failure when the number reaches zero, not before.

  python3 build/check_holders.py
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = re.compile(r'(?:يقول|تقل|يرى|ترى|يذكر|تذكر)\s+(?:إن|أن)|يقول\s+به')
NAMED = re.compile(r'(?:يقول|تقول|يرى|ترى|يذكر|تذكر)\s+[^.]{0,40}?(?:حسن|الدين|صالح|حواس|فخري|الرافعي|البصير|مسبرو|بتري|مهران|لينر|ستادلمان|مانيتون|هيرودوت|مير)\b')


def main(argv):
    warn = named = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'data/kings/*.json'))):
        if path.endswith(('index.json', 'old-kingdom.json')) or '.images.' in path:
            continue
        d = json.load(open(path, encoding='utf-8'))
        slug = os.path.basename(path)[:-5]
        for s in d.get('sections') or []:
            for i, q in enumerate(s.get('paragraphs') or []):
                t = q.get('text') or ''
                if not REPORT.search(t) or q.get('holder'):
                    continue
                if NAMED.search(t):
                    named += 1
                    continue
                warn += 1
                print('WARN %-24s %-8s %s' % (slug, s.get('id'), t[:90]))
    print('%d paragraph(s) report without a holder, %d name the speaker in the sentence'
          % (warn, named))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
