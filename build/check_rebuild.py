#!/usr/bin/env python3
"""Stop a rebuild that ships less than the page it replaces.

A generator that emits less than the page it replaces is not a refactor, it is a
deletion, and the diff will not show it because the lost markup is generated, not
written. So compare the rendered page against the rendered page.

    python3 build/check_rebuild.py                 # every page changed against the base
    python3 build/check_rebuild.py 069-rmsys-alawl # named pages

The base is build/base_commit.txt, the sha publish.sh writes down from origin/main
before it runs the gates. It is not HEAD: publish.sh commits before it pushes, so at
gate time the working tree is clean, `git diff HEAD` is empty, and the check compared
HEAD with itself. Measured on 33e98f18, 20 Dec 2026: it printed
«no page changed against HEAD» and exited 0 on a tree it was supposed to guard. It is
not origin/main either, because the build tree's origin can be a local folder.
If the base is missing or is not a commit in this repository the check fails instead
of passing: a rebuild check with no tree to compare against checks nothing.

The old page is read from git (base:path) and the new one from disk, then six
counts are taken on each: banner images, <picture> elements, WebP sources,
<details> sections, <img> elements and the length of the visible text.

banner, picture, webp, details and img must come out equal.

<picture> and its WebP source are counted separately from class="bnr" because a
banner keeps that class when it loses its responsive wrapper: a regenerated page
rewrites <picture><source type="image/webp"> as a plain <img class="bnr">, the
banner count never moves, and the page silently stops serving WebP. Counting the
tag that disappears is the only way the check sees it.

A drop in any of them fails the check and stops the push, naming the page and the
count. The character count is reported, and a drop is a warning rather than a
failure, because replacing prose is allowed to shorten it.

A number without a place is not a report. On 2026-12-15 this check and the content
diff both said «6 tokens lost» on sites/02-sqarh; the count named no sentence, so
it could not be judged. Reading the page showed the gallery card had been renamed
from «صور مجموعة هرم زوسر المدرج» to «صور مجموعة زوسر»: the sentence the count was
protecting was a heading. The number opened the question; the page answered it.
So when a count moves, print the file and the word, then open the page and find
the sentence before deciding whether the change is allowed.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def counts(html):
    return {
        'bnr': len(re.findall(r'class="bnr"', html)),
        'picture': html.count('<picture'),
        'webp': html.count('type="image/webp"'),
        'details': html.count('<details'),
        'img': html.count('<img'),
        'chars': len(re.sub(r'<[^>]+>', '', html)),
    }


def section_ids(html):
    return set(re.findall(r'<details[^>]*id="([a-z0-9-]+)"', html))


BASE_FILE = os.path.join(ROOT, 'build', 'base_commit.txt')


def base_commit():
    """The tree to compare against: the sha publish.sh wrote into build/base_commit.txt."""
    if not os.path.exists(BASE_FILE):
        return None
    sha = open(BASE_FILE, encoding='utf-8').read().strip()
    if not re.match(r'^[0-9a-f]{7,40}$', sha):
        return None
    out = subprocess.run(['git', 'cat-file', '-t', sha], cwd=ROOT, capture_output=True)
    if out.returncode != 0 or out.stdout.decode('utf-8').strip() != 'commit':
        return None
    return sha


def committed(path, base):
    try:
        out = subprocess.run(['git', 'show', '%s:%s' % (base, path)], cwd=ROOT,
                             capture_output=True, check=True)
        return out.stdout.decode('utf-8')
    except subprocess.CalledProcessError:
        return None


def changed_pages(base):
    out = subprocess.run(['git', 'diff', '--name-only', base, '--', 'kings'],
                         cwd=ROOT, capture_output=True, check=True)
    slugs = set()
    for line in out.stdout.decode('utf-8').splitlines():
        m = re.match(r'kings/([^/]+)/index\.html$', line)
        if m:
            slugs.add(m.group(1))
    return sorted(slugs)


SANCTIONS = os.path.join(ROOT, 'build', 'known_markup_losses.txt')


def sanctions():
    """Markup a page is allowed to lose, per build/known_markup_losses.txt."""
    out = {}
    if not os.path.exists(SANCTIONS):
        return out
    for line in open(SANCTIONS, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [x.strip() for x in line.split('|')]
        path = parts[0]
        allow = {}
        for x in parts[1:]:
            m = re.match(r'^(bnr|picture|webp|details|img)\s+-\s*(\d+)$', x)
            if m:
                allow[m.group(1)] = int(m.group(2))
            m = re.match(r'^sections\s*:\s*(\S+)$', x)
            if m:
                allow.setdefault('sections', set()).add(m.group(1))
        if allow:
            out[path] = allow
    return out


def main(argv):
    base = base_commit()
    if base is None:
        print('FAIL base: build/base_commit.txt is missing, empty, or does not name a commit in '
              'this repository. A rebuild check with no tree to compare against checks nothing.')
        return 1
    slugs = argv or changed_pages(base)
    if not slugs:
        print('no page changed against base %s' % base[:8])
        return 0
    failures = 0
    allowed = sanctions()
    used = set()
    for slug in slugs:
        path = 'kings/%s/index.html' % slug
        old = committed(path, base)
        if old is None:
            print('%-24s new since base %s, nothing to compare' % (slug, base[:8]))
            continue
        on_disk = os.path.join(ROOT, path)
        if not os.path.exists(on_disk):
            failures += 1
            print('FAIL %-24s the page is gone since base %s' % (slug, base[:8]))
            continue
        new = open(on_disk, encoding='utf-8').read()
        o, n = counts(old), counts(new)
        drops = {k: (o[k], n[k]) for k in ('bnr', 'picture', 'webp', 'details', 'img') if n[k] < o[k]}
        # a page can keep every image and still lose a section: the four counts
        # would pass and the page would be broken
        lost = sorted(section_ids(old) - section_ids(new))
        named = allowed.get(path, {}).get('sections', set())
        if lost and named:
            for sec in list(lost):
                if sec in named:
                    used.add((path, 'sections:' + sec))
                    lost.remove(sec)
        if lost:
            drops['sections'] = (len(section_ids(old)), len(lost))
        grown = ' chars %d -> %d' % (o['chars'], n['chars']) if o['chars'] != n['chars'] else ''
        sanctioned = {}
        for k in list(drops):
            cap = allowed.get(path, {}).get(k, 0)
            if cap and o[k] - n[k] <= cap:
                sanctioned[k] = o[k] - n[k]
                del drops[k]
                used.add((path, k))
        if sanctioned:
            grown += ' (sanctioned: %s)' % ', '.join('%s -%d' % kv for kv in sorted(sanctioned.items()))
        if drops:
            failures += 1
            detail = ', '.join(
                ('sections: %s gone' % ', '.join(lost)) if k == 'sections'
                else '%s %d -> %d' % (k, v[0], v[1]) for k, v in drops.items())
            print('FAIL %-24s %s%s' % (slug, detail, grown))
        else:
            print('ok   %-24s bnr %d, picture %d, webp %d, details %d, img %d%s'
                  % (slug, n['bnr'], n['picture'], n['webp'], n['details'], n['img'], grown))
    stale = 0
    for path, allow in allowed.items():
        for k, v in allow.items():
            if k == 'sections':
                for sec in sorted(v):
                    if (path, 'sections:' + sec) not in used:
                        stale += 1
                        print('STALE sanction: %s sections:%s no longer happens; delete the line'
                              % (path, sec))
                continue
            if (path, k) not in used:
                stale += 1
                print('STALE sanction: %s %s -%d no longer happens; delete the line'
                      % (path, k, v))
    if failures:
        print('%d page(s) lose blocks. Push stops here.' % failures)
    if stale:
        print('%d sanction(s) no longer catch anything. A list that grows and ages is not a '
              'list. Push stops here.' % stale)
    if failures or stale:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
