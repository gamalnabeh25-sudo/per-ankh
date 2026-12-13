#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail loudly if any page link in the atlas data points at a directory that is not there.

Checks, in this order:
  1. every `page` value in data/sites/sites.json resolves to a real folder with an index.html
  2. every href to sites/<id>/ inside sites/index.html resolves
  3. every site folder that exists but is linked from nowhere is reported
Exit code 1 when anything is broken, so it can gate a build.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
bad = []

import os
if os.path.exists('data/sites/sites.json'):
    data = json.load(open('data/sites/sites.json', encoding='utf-8'))['sites']
else:
    print('NOTE: data/sites/sites.json is not in this tree; site card links are checked from sites/index.html and index.html only.')
    data = []
linked = set()
for s in data:
    p = s.get('page')
    if not p:
        continue
    folder = p.rstrip('/')
    linked.add(os.path.basename(folder))
    if not os.path.isfile(os.path.join(folder, 'index.html')):
        bad.append('sites.json: %s (%s) -> %s has no index.html' % (s['id'], s['name_ar'], p))

idx = open('sites/index.html', encoding='utf-8').read()
for href in sorted(set(re.findall(r'href="(?:\.\./)?(sites/[a-z0-9-]+/?)"', idx))):
    folder = href.rstrip('/')
    if not os.path.isfile(os.path.join(folder, 'index.html')):
        bad.append('sites/index.html links %s which has no index.html' % href)


# 4. the home page carries its own pin list with page paths; check those too
home = open('index.html', encoding='utf-8').read()
for path in sorted(set(re.findall(r"page:'(sites/[a-z0-9-]+/)'", home))):
    if not os.path.isfile(os.path.join(path, 'index.html')):
        bad.append('index.html pin -> %s has no index.html' % path)

dirs = {d for d in os.listdir('sites') if os.path.isdir(os.path.join('sites', d))}
orphans = sorted(dirs - linked)

print('records with a page:', sum(1 for s in data if s.get('page')))
print('site folders:', len(dirs), '| linked from sites.json:', len(linked))
print('folders with no link in sites.json:', orphans or 'none')
if bad:
    print('\nBROKEN LINKS (%d):' % len(bad))
    for b in bad:
        print('  -', b)
    sys.exit(1)
print('\nno broken page links')
