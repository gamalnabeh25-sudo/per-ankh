#!/usr/bin/env python3
"""A play button's name must be the section it plays, and a rebuild must not take it back.

Three failures, all of them silent in a screenshot:

  1. an enabled .lbtn whose aria-label does not contain the section's own title
     (the screen reader says «استمع إلى هذا القسم» and nothing else);
  2. a button that carries data-title and no aria-label — the old shape, which the
     renderer used to emit, so a page rebuilt from data loses the name;
  3. a page whose count of named buttons fell, or of data-title-only buttons rose,
     against build/base_commit.txt — the change of type between before and after.

A picture without alt is the same class of loss and is counted here too.

  python3 build/check_aria_names.py            # report and exit 1 on any failure
"""
import glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BTN = re.compile(r'<button[^>]*class="[^"]*\blbtn\b[^"]*"[^>]*>')
ATTR = lambda tag, name: (re.search(r'%s="([^"]*)"' % name, tag) or [None, None])[1]
SEC = re.compile(r'<details[^>]*id="([^"]+)"[^>]*>(.*?)</details>', re.S)
TITLE = re.compile(r'<span class="pa-sec-t">(.*?)</span>', re.S)
IMG = re.compile(r'<img\b[^>]*>')


def text(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def base_commit():
    p = os.path.join(ROOT, 'build', 'base_commit.txt')
    if not os.path.exists(p):
        return None
    sha = open(p, encoding='utf-8').read().strip()
    if not sha:
        return None
    r = subprocess.run(['git', '-C', ROOT, 'cat-file', '-e', sha + '^{commit}'])
    return sha if r.returncode == 0 else None


def titles(html):
    """The section's own name, from wherever that page keeps it.

    King pages carry <span class="pa-sec-t">; the beliefs and site pages carry the
    name in the <summary> that follows the id. Both are the page's own words, so a
    label derived from either is the section's name and not a guess.
    """
    out = {}
    for sid, body in SEC.findall(html):
        m = TITLE.search(body)
        if m:
            out[sid] = text(m.group(1))
    for m in re.finditer(r'id="([^"]+)"', html):
        sid = m.group(1)
        if sid in out:
            continue
        tail = html[m.end():m.end() + 4000]
        sm = re.search(r'<summary[^>]*>(.*?)</summary>', tail, re.S)
        if sm:
            t = text(re.sub(r'<button.*?</button>', ' ', sm.group(1), flags=re.S))
            t = re.sub(r'^\s*\d+\s*', '', t).strip()
            if t:
                out[sid] = t
    return out


def counts(html):
    """Distinct players named, not buttons counted.

    A page carrying the same player twice reported 25 names for 15 sections, so removing
    the duplicate read as «a rebuild took the names back». The unit is the section the
    button plays, and the duplicate itself is what the check below fails on.
    """
    named = set(); bare = 0; free = 0
    for tag in BTN.findall(html):
        al = ATTR(tag, 'aria-label')
        dt = ATTR(tag, 'data-title')
        sid = ATTR(tag, 'data-s') or ('#%d' % free)
        if not ATTR(tag, 'data-s'):
            free += 1
        if al:
            named.add(sid)
        elif dt:
            bare += 1
    return len(named), bare


def main():
    base = base_commit()
    pages = [p for p in glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)
             if not os.path.relpath(p, ROOT).startswith(('build/', 'docs/'))]
    bad_label = []; bare_btn = []; regressed = []; duplicated = []; no_alt = 0; no_alt_pages = set()
    checked = 0
    for path in pages:
        rel = os.path.relpath(path, ROOT)
        html = open(path, encoding='utf-8', errors='replace').read()
        t = titles(html)
        checked += 1
        seen_s = {}
        for tag in BTN.findall(html):
            sid0 = ATTR(tag, 'data-s')
            if sid0:
                seen_s[sid0] = seen_s.get(sid0, 0) + 1
        for sid0, k in seen_s.items():
            if k > 1:
                duplicated.append('%s %s ×%d' % (rel, sid0, k))
        for tag in BTN.findall(html):
            if 'disabled' in tag:
                continue
            al = ATTR(tag, 'aria-label'); dt = ATTR(tag, 'data-title'); sid = ATTR(tag, 'data-s')
            if dt and not al:
                bare_btn.append('%s %s' % (rel, sid or '?'))
                continue
            want = dt or t.get(sid or '', '')
            if want and (not al or want not in al):
                bad_label.append('%s %s want «%s» got «%s»' % (rel, sid or '?', want[:40], (al or '')[:40]))
        for tag in IMG.findall(html):
            if 'alt=' not in tag:
                no_alt += 1; no_alt_pages.add(rel)
        if base:
            old = subprocess.run(['git', '-C', ROOT, 'show', '%s:%s' % (base, rel)],
                                 capture_output=True, text=True)
            if old.returncode == 0:
                on, ob = counts(old.stdout)
                nn, nb = counts(html)
                if nn < on or nb > ob:
                    regressed.append('%s named %d -> %d · data-title-only %d -> %d' % (rel, on, nn, ob, nb))
    print('aria names: %d page(s) checked · %d enabled button(s) with a generic label · '
          '%d button(s) with data-title only · %d page(s) that lost names against base · '
          '%d image(s) without alt on %d page(s) · %d section(s) with two players'
          % (checked, len(bad_label), len(bare_btn), len(regressed), no_alt, len(no_alt_pages),
             len(duplicated)))
    for line in bad_label[:12]:
        print('  GENERIC %s' % line)
    for line in bare_btn[:12]:
        print('  NO-NAME %s' % line)
    for line in regressed[:12]:
        print('  REGRESSED %s' % line)
    for line in duplicated[:12]:
        print('  DUPLICATE %s' % line)
    if bad_label or bare_btn or regressed or duplicated or no_alt:
        print('FAIL: a play button that does not say what it plays, a rebuild that took the name back, or a section with two players')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
