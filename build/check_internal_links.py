#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Crawl every HTML page in the site and report internal links that point at nothing.

This is the guard that belongs in publish.sh: a page that links to a page nobody wrote
is worse than a page with no link, because it promises and then fails.

Every href is resolved against the page that carries it, never against the site root, and
every miss is printed with the page and the line that points at it: a count without "who
points here" is not evidence. Script and style bodies are blanked out first, keeping their
newlines so line numbers stay true; a URL assembled inside JavaScript is not a link the
browser fetches at load.

Usage: python3 build/check_internal_links.py [--quiet]
Exit 1 when anything is broken.
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
QUIET = '--quiet' in sys.argv

ATTR = re.compile(r'(?<![\w-])(?:href|src)\s*=\s*"([^"]+)"', re.I)
# script and style bodies carry JS/CSS, not links: au.src="/kings/x/audio/"+id+".mp3"
NON_MARKUP = re.compile(r'(?is)<(script|style)\b.*?</\1>')
SKIP = ('http://', 'https://', 'mailto:', 'tel:', '#', 'javascript:', 'data:', '//')


def exists(target):
    if os.path.isfile(target):
        return True
    if os.path.isdir(target):
        return os.path.isfile(os.path.join(target, 'index.html'))
    return False


def blank(match):
    """Replace a script or style body with spaces, keeping its newlines."""
    return re.sub(r'[^\n]', ' ', match.group(0))


pages = []
for base, dirs, files in os.walk('.'):
    dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('node_modules', 'vendor')]
    for f in files:
        if f.endswith('.html'):
            pages.append(os.path.normpath(os.path.join(base, f)))

broken = {}
for page in pages:
    try:
        text = open(page, encoding='utf-8').read()
    except UnicodeDecodeError:
        continue
    text = NON_MARKUP.sub(blank, text)
    for lineno, line in enumerate(text.split('\n'), 1):
        for raw in ATTR.findall(line):
            link = html.unescape(raw.strip())
            if not link or link.lower().startswith(SKIP):
                continue
            # a link built at run time by a template literal is not a link in the file
            if any(t in link for t in ('${', "'+", "+'", '"+', '+"', '`', ' + ')):
                continue
            path = link.split('#')[0].split('?')[0]
            if not path:
                continue
            if path.startswith('/'):
                target = os.path.normpath('.' + path)
            else:
                target = os.path.normpath(os.path.join(os.path.dirname(page), path))
            if not exists(target):
                broken.setdefault(link, set()).add('%s:%d' % (page, lineno))

print('pages scanned:', len(pages))
if broken:
    print('broken internal links:', len(broken))
    if not QUIET:
        for link in sorted(broken):
            srcs = sorted(broken[link])[:3]
            print('  %-46s <- %s%s' % (link, ', '.join(srcs), ' …' if len(broken[link]) > 3 else ''))
    sys.exit(1)
print('no broken internal links')
