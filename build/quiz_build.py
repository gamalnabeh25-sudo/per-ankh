#!/usr/bin/env python3
"""Inject a page quiz into a page from data/quiz/<site path>.json.

    python3 build/quiz_build.py kings/003-gr kings/004-gt
    python3 build/quiz_build.py --all

The page keeps its own copy of the questions as JSON in the HTML (no extra
request, works without JavaScript fetching anything), and one shared script
renders and scores it. Re-running replaces the previous block in place.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiz_check

ROOT = quiz_check.ROOT
QUIZ_DIR = quiz_check.QUIZ_DIR
VERSION = '2'   # keep in step with the assets' version served on main

START = '<!--quiz:start-->'
END = '<!--quiz:end-->'
OLD_SECTION = re.compile(r'<section class="xblk" id="quiz".*?</section>', re.S)


def page_path(rel):
    for candidate in (os.path.join(ROOT, rel, 'index.html'), os.path.join(ROOT, rel + '.html')):
        if os.path.exists(candidate):
            return candidate
    raise SystemExit('no page for %s' % rel)


def build_block(data):
    n = len(data['questions'])
    pass_mark = data.get('pass') or -(-n * 8 // 10)
    sub = '%d سؤالًا من نص هذه الصفحة، والنجاح من %d.' % (n, pass_mark)
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return (
        START
        + '<section class="xblk" id="quiz" aria-label="اختبر نفسك">'
        + '<h2>اختبر نفسك</h2>'
        + '<p class="sub">' + sub + '</p>'
        + '<div class="qprog" id="qprog"></div>'
        + '<div id="qbox"></div>'
        + '<div id="qres" style="display:none"></div>'
        + '</section>'
        + '<script type="application/json" id="quiz-data">' + payload + '</script>'
        + '<script src="/assets/quiz.js?v=' + VERSION + '" defer></script>'
        + END
    )


def strip_inline_quiz(html):
    """Remove the hand-written inline quiz that predates assets/quiz.js."""
    i = html.find('var Q=[[')
    if i < 0:
        return html
    tail = html.find('// citation cards', i)
    if tail < 0:
        raise SystemExit('inline quiz found but its end marker is missing; edit by hand')
    cut = html.rfind('show();', i, tail)
    if cut < 0:
        raise SystemExit('inline quiz found but its render call is missing; edit by hand')
    return html[:i] + html[cut + len('show();'):]


def inject(rel, data):
    # A question exempted by name in quiz_check.KNOWN_QUESTIONS is not written either: the
    # page keeps the rest of its questions and the build is not stopped by one it cannot
    # support. The skip is printed, so it is visible in the log rather than silent.
    kept = [q for n, q in enumerate(data.get('questions') or [], 1)
            if (rel, n) not in quiz_check.KNOWN_QUESTIONS]
    for n in range(1, len(data.get('questions') or []) + 1):
        if (rel, n) in quiz_check.KNOWN_QUESTIONS:
            print('%s: skipping q%d, exempted by name in quiz_check.KNOWN_QUESTIONS' % (rel, n))
    data = dict(data, questions=kept)
    path = page_path(rel)
    with open(path, encoding='utf-8') as fh:
        html = fh.read()
    html = re.sub(re.escape(START) + '.*?' + re.escape(END), '', html, flags=re.S)
    html = OLD_SECTION.sub('', html)
    html = strip_inline_quiz(html)

    if '/assets/quiz.css' not in html:
        link = '<link rel="stylesheet" href="/assets/quiz.css?v=%s">' % VERSION
        if '</head>' in html:
            html = html.replace('</head>', link + '</head>', 1)
        else:
            raise SystemExit('%s: no </head>' % rel)

    block = build_block(data)
    for anchor in ('</article>', '<aside class="abt"', '</main>', '</body>'):
        if anchor in html:
            html = html.replace(anchor, block + anchor, 1)
            break
    else:
        raise SystemExit('%s: no place to put the quiz' % rel)

    if html.count('id="qbox"') != 1:
        raise SystemExit('%s: %d quiz boxes after injection' % (rel, html.count('id="qbox"')))

    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(html)
    return len(data['questions'])


def main(argv):
    args = argv[1:]
    data = quiz_check.load_all()
    if not args:
        raise SystemExit('give page paths or --all')
    targets = sorted(data) if args == ['--all'] else args
    seen = {}
    problems = []
    for rel in targets:
        if rel not in data:
            problems.append('no quiz data for %s' % rel)
            continue
        problems += quiz_check.check(rel, data[rel], seen)
    if problems:
        for p in problems:
            print('FAIL', p)
        raise SystemExit('refusing to inject: %d problems' % len(problems))
    for rel in targets:
        n = inject(rel, data[rel])
        print('ok %s: %d questions' % (rel, n))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
