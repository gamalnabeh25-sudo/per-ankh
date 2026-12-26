#!/usr/bin/env python3
"""Pre-commit guard for any changed HTML file. Three hard stops:
 (a) the file shrank more than 10% against origin/main  -> stop
 (b) a <style> or <script> is opened and not closed     -> stop
 (c) <body> is missing or appears more than once        -> stop
Usage: check_html_safety.py [--all] [path ...]
  paths     check these files (missing ones are skipped)
  --all     check every HTML file that differs from origin/main, staged or in the working tree
A deliberate big shrink passes with:  ALLOW_SHRINK=path1,path2 check_html_safety.py ...
"""
import os, re, subprocess, sys

def git(*a):
    try:
        return subprocess.run(['git', *a], capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return ''

def published(path):
    out = subprocess.run(['git', 'show', 'origin/main:' + path], capture_output=True, timeout=60)
    return out.stdout if out.returncode == 0 else None

def check(path, allow):
    if not os.path.isfile(path):
        return []
    raw = open(path, 'rb').read()
    txt = raw.decode('utf-8', 'replace')
    bad = []
    base = published(path)
    if base is not None and path not in allow:
        if len(raw) < len(base) * 0.9:
            bad.append('shrank %d -> %d bytes (%.0f%%) against origin/main'
                       % (len(base), len(raw), 100.0 * len(raw) / max(len(base), 1)))
    for tag in ('style', 'script'):
        opens = len(re.findall(r'<%s\b' % tag, txt, re.I))
        closes = len(re.findall(r'</%s\s*>' % tag, txt, re.I))
        if opens != closes:
            bad.append('<%s> opened %d, closed %d' % (tag, opens, closes))
    bodies = len(re.findall(r'<body\b', txt, re.I))
    if bodies != 1:
        bad.append('<body> appears %d times' % bodies)
    return bad

def targets(args):
    if '--all' in args:
        out = set()
        for spec in ('--cached', None):
            cmd = ['diff', '--name-only', '--diff-filter=ACMR', 'origin/main']
            if spec:
                cmd.insert(1, spec)
            out |= {p for p in git(*cmd).splitlines() if p.endswith('.html')}
        out |= {p for p in git('ls-files', '--others', '--exclude-standard').splitlines() if p.endswith('.html')}
        return sorted(out)
    return [a for a in args if not a.startswith('--')]

def main():
    args = sys.argv[1:]
    allow = {p for p in os.environ.get('ALLOW_SHRINK', '').split(',') if p}
    paths = targets(args)
    if not paths:
        print('html safety: no changed HTML files')
        return 0
    failed = 0
    for p in paths:
        bad = check(p, allow)
        if bad:
            failed += 1
            for b in bad:
                print('FAIL %s: %s' % (p, b))
    print('html safety: %d file(s) checked, %d failed' % (len(paths), failed))
    return 1 if failed else 0

if __name__ == '__main__':
    sys.exit(main())
