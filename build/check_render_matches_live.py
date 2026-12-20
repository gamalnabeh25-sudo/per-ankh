#!/usr/bin/env python3
"""The renderer must be able to reproduce the page it claims to render.

`build/render_king.py` reads a page, rewrites its article block from `data/kings/<slug>.json`
and writes the page back in place. So a full rebuild of the king pages is only as safe as the
renderer's ability to give back what it took: every picture, every banner, every section.

It cannot, today. On 058 it emits one `<picture>` where the page has seven; on 059, one where
the page has eleven. A rebuild would quietly drop the responsive images, the page would look
right on a desktop and wrong on a phone, and nothing in the gate list would say a word.

So this renders a page into a throwaway directory - never the page itself - and compares what
comes back with what is there:

  * `<picture>` count, which is the failure that started this;
  * section ids, because a section the renderer forgets is a section that stops existing;
  * banner count, because a banner is content, not decoration.

A page whose article block the renderer refuses is reported as refused, with the reason. It is
not a pass and it is not a failure of the page: it says the renderer has nothing to say about
that page, which is a fact worth printing on every run.

  python3 build/check_render_matches_live.py                 # 058 and 059
  python3 build/check_render_matches_live.py 058-... 059-...  # named pages
"""
import importlib.util
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
def _all_kings():
    """Every king page that has data beside it.

    Two hand-picked slugs were the default, and publish.sh calls this with no
    arguments — so the gate reported «2 page(s) checked» while 154 pages could lose
    their banners on a rebuild, and 0080 fixed exactly that for 114 of them. A guard
    that reads two pages is a guard for two pages."""
    out = []
    kdir = os.path.join(ROOT, 'kings')
    if not os.path.isdir(kdir):
        return out
    for slug in sorted(os.listdir(kdir)):
        if (os.path.exists(os.path.join(kdir, slug, 'index.html'))
                and os.path.exists(os.path.join(ROOT, 'data', 'kings', slug + '.json'))):
            out.append(slug)
    return out


DEFAULT = _all_kings()

# The known list is the same file whichever way this runs. It used to be loaded only when
# --baseline was passed, so the default run counted the two pages on it as new failures and
# the two modes reported the same 25 mismatches as different numbers: '25 new' here and
# '2 known + 23 failures' there. A gate that labels one number two ways is a gate nobody can
# quote, so the file is the default and the count is printed split, in both modes.
DEFAULT_BASELINE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'known_render_defects.txt')


def load_renderer():
    spec = importlib.util.spec_from_file_location('render_king', os.path.join(HERE, 'render_king.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


QUIZ = None


def load_quiz():
    """The quiz writer and its loader, loaded the way the renderer is.

    publish.sh never runs quiz_build, so a page rebuilt by render_king alone comes out
    without the quiz block: the guard then reads «quiz 1 live vs 0 rendered» on every
    page that carries one, and 23 pages read as new defects that are not defects. The
    fix is not to relax the comparison — it is to compare two complete pages. The quiz
    is injected into the temp copy after the render, so the tree is still never written.

    quiz_build does `import quiz_check` and copies its ROOT at import time, so the
    loader has to be in sys.modules before the writer is executed."""
    global QUIZ
    if QUIZ is None:
        for name in ('quiz_check', 'quiz_build'):
            spec = importlib.util.spec_from_file_location(
                name, os.path.join(HERE, name + '.py'))
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
        QUIZ = sys.modules['quiz_check'], sys.modules['quiz_build']
    return QUIZ


def counts(html):
    return {
        'picture': len(re.findall(r'<picture\b', html)),
        'img': len(re.findall(r'<img\b', html)),
        'sections': sorted(re.findall(r'<details[^>]*\bid="([^"]+)"', html)),
        'banners': len(re.findall(r'class="[^"]*\bbanner\b', html)),
        # The quiz is not a <details> section: it is <section class="xblk" id="quiz">,
        # written by build/quiz_build.py, which publish.sh never runs. Counted here so a
        # rebuild that drops it cannot print ok. This counts the block, not its questions:
        # 24 pages carry one, and a rebuild that empties it while keeping the tag passes.
        'quiz': len(re.findall(r'id="quiz"', html)),
    }


def render_into_temp(rk, slug):
    """Render slug with ROOT pointed at a copy, so the page in the tree is never written."""
    tmp = tempfile.mkdtemp(prefix='rendercheck-')
    try:
        os.makedirs(os.path.join(tmp, 'data', 'kings'))
        os.makedirs(os.path.join(tmp, 'kings', slug))
        shutil.copy(os.path.join(ROOT, 'data', 'kings', slug + '.json'),
                    os.path.join(tmp, 'data', 'kings', slug + '.json'))
        shutil.copy(os.path.join(ROOT, 'kings', slug, 'index.html'),
                    os.path.join(tmp, 'kings', slug, 'index.html'))
        here = rk.ROOT
        rk.ROOT = tmp
        try:
            rk.main(slug)
        finally:
            rk.ROOT = here
        # The renderer writes the article; quiz_build writes the quiz block that sits
        # beside it. A rebuild in the real pipeline runs both, so the comparison has to
        # run both too, or it measures the renderer against a page it never produced.
        qc, qb = load_quiz()
        here_qc, here_qb = qc.ROOT, qb.ROOT
        qc.ROOT = qb.ROOT = tmp
        try:
            # quiz_check.load_all() keys a page as 'kings/<slug>', the way quiz_build.page_path
            # takes it, not as the html path.
            rel = 'kings/%s' % slug
            quiz = qc.load_all().get(rel)
            # The real path, not a shortcut: quiz_build refuses a page whose quiz does not
            # pass quiz_check, so the comparison has to refuse it too. Injecting the block
            # without the check made this guard say «complete page» about a page the writer
            # itself refuses (001-narmr q17, 20 Dec). A guard that skips the check is a
            # script that says fine.
            if quiz is None:
                if 'id="quiz"' in open(os.path.join(ROOT, 'kings', slug, 'index.html'),
                                       encoding='utf-8').read():
                    return None, 'the page carries a quiz and there is no quiz data for it'
            else:
                problems = qc.check(rel, quiz)
                if problems:
                    return None, 'quiz_build would refuse: ' + ' | '.join(problems[:3])
                qb.inject(rel, quiz)
        finally:
            qc.ROOT, qb.ROOT = here_qc, here_qb
        out = open(os.path.join(tmp, 'kings', slug, 'index.html'), encoding='utf-8').read()
        return out, None
    except SystemExit as e:
        return None, str(e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def known_lines(path):
    """Slugs the renderer is known not to reproduce.

    Two shapes live in this file: a bare slug, and a full line carrying its owner and
    the day it must be fixed by («kings/<slug>/index.html | owner: .. | by: .. | why: ..»).
    The second is the one to use — a known defect with nobody's name on it is a defect
    nobody has taken — but the first still has to be read, so a line is reduced to its
    slug whichever shape it is written in."""
    if not path or not os.path.exists(path):
        return set()
    out = set()
    for line in open(path, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if not line:
            continue
        first = line.split('|')[0].strip().split()[0]
        if first.startswith('kings/') and '/index.html' in first:
            first = first.split('/')[1]
        out.add(first)
    return out


def main(argv):
    baseline = DEFAULT_BASELINE
    if '--baseline' in argv:
        i = argv.index('--baseline')
        baseline = argv[i + 1] if i + 1 < len(argv) else None
    regenerated = None
    if '--regenerated' in argv:
        i = argv.index('--regenerated')
        regenerated = argv[i + 1] if i + 1 < len(argv) else None
    skip = {argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ('--baseline', '--regenerated')}
    slugs = [a for a in argv if not a.startswith('-') and a not in skip] or DEFAULT
    known = known_lines(baseline)
    rk = load_renderer()
    failures = []
    refused_pages = []
    known_hits = 0
    # A page this build did not regenerate from data cannot be compared against the data:
    # the renderer's output for it is a hypothetical, not a change. Those pages are
    # reported as not applicable and stay out of the denominator. A page that was
    # regenerated is compared whole — quiz included — and any difference is a failure.
    regen = None
    if regenerated is not None:
        regen = set()
        if os.path.exists(regenerated):
            for line in open(regenerated, encoding='utf-8'):
                line = line.split('#')[0].strip()
                if line:
                    regen.add(line.split('/')[1] if line.startswith('kings/') else line)
    not_applicable = []
    compared = 0
    for slug in slugs:
        if regen is not None and slug not in regen:
            print('N/A  %-28s not regenerated in this build' % slug)
            not_applicable.append(slug)
            continue
        compared += 1
        path = os.path.join(ROOT, 'kings', slug, 'index.html')
        if not os.path.exists(path):
            print('SKIP %-28s no page at kings/%s/index.html' % (slug, slug))
            failures.append((slug, 'no page'))
            continue
        if not os.path.exists(os.path.join(ROOT, 'data', 'kings', slug + '.json')):
            # A page with no data is not rendered from data at all (142-amnmsw is a
            # noindex stub pointing at 074). There is nothing to compare it against.
            print('SKIP %-28s no data at data/kings/%s.json' % (slug, slug))
            continue
        live = open(path, encoding='utf-8').read()
        rendered, refused = render_into_temp(rk, slug)
        if rendered is None:
            # «No article block» is not a judgement, it is a missing tag: the renderer
            # rewrites <article class="pa-article">, and 35 pages are on the older shape
            # (<main class="wrap"> with its sections straight inside). They are refused
            # rather than corrupted, but they cannot be rebuilt from data at all.
            shape = 'old shape, no <article>' if '<article' not in live else 'article present'
            print('REFUSED %-25s %s: %s' % (slug, shape, refused))
            refused_pages.append(slug)
            # An old-shape page cannot be rebuilt at all, and saying so is the whole point of
            # the line. A refusal on a page that has the article shape is the writer saying it
            # cannot produce this page: the quiz check, or no quiz data for a page that carries
            # one. That must stop the run. A refusal that exits 0 lets the build write the page
            # and lose the block quietly, which is the defect this guard exists to prevent.
            if shape == 'article present':
                failures.append((slug, refused))
            continue
        a, b = counts(live), counts(rendered)
        bad = []
        if a['picture'] != b['picture']:
            bad.append('picture %d live vs %d rendered' % (a['picture'], b['picture']))
        if a['img'] != b['img']:
            bad.append('img %d live vs %d rendered' % (a['img'], b['img']))
        if a['banners'] != b['banners']:
            bad.append('banner %d live vs %d rendered' % (a['banners'], b['banners']))
        if a['quiz'] != b['quiz']:
            bad.append('quiz %d live vs %d rendered' % (a['quiz'], b['quiz']))
        lost = [s for s in a['sections'] if s not in b['sections']]
        added = [s for s in b['sections'] if s not in a['sections']]
        if lost:
            bad.append('section(s) lost: %s' % ', '.join(lost[:12]))
        if added:
            bad.append('section(s) the page does not have: %s' % ', '.join(added[:12]))
        if bad:
            line = 'FAIL %-28s %s' % (slug, ' | '.join(bad))
            if slug in known:
                known_hits += 1
                print('known %-27s %s' % (slug, ' | '.join(bad)))
            else:
                print(line)
                failures.append((slug, '; '.join(bad)))
        else:
            print('ok   %-28s picture %d · img %d · banner %d · sections %d'
                  % (slug, a['picture'], a['img'], a['banners'], len(a['sections'])))
    rebuilt = compared - len(refused_pages) - known_hits - len(failures)
    if regen is not None:
        print('render guard: regenerated: %d \u00b7 compared: %d \u00b7 not applicable: %d \u00b7 '
              'refused: %d \u00b7 mismatch(es): %d (%d known \u00b7 %d new)'
              % (len(regen), compared, len(not_applicable), len(refused_pages),
                 known_hits + len(failures), known_hits, len(failures)))
        if not regen:
            print('render guard: this build regenerated no king page from data, so there is '
                  'nothing to compare against the data. %d page(s) are listed above as not '
                  'applicable, not passed.' % len(not_applicable))
        elif not_applicable:
            shown = not_applicable[:30]
            more = len(not_applicable) - len(shown)
            print('render guard: not applicable, by name: %s%s'
                  % (' '.join(shown), (' … and %d more' % more) if more else ''))
    else:
        print('render guard: %d checked \u00b7 %d rebuilt \u00b7 %d refused (no <article>) \u00b7 '
              'mismatch(es): %d (%d known \u00b7 %d new)'
              % (compared, rebuilt, len(refused_pages), known_hits + len(failures),
                 known_hits, len(failures)))
    if failures:
        print('render guard: the renderer cannot reproduce the page, so a rebuild from data is a '
              'deletion, not an edit. Do not rebuild the king pages until this is green.')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
