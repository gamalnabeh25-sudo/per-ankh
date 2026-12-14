#!/usr/bin/env python3
"""Run the contrast guard over every page and group what fails, by CSS class.

The guard answers "is this text readable". This answers "which rule makes it
unreadable", which is what you need to fix it at the source instead of page by
page. Writes /tmp/contrast_all.json and prints the groups.

  python3 build/contrast_report.py            # every page under the site
  python3 build/contrast_report.py --limit 20
"""
import collections, glob, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location('cc', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check_contrast.py'))
cc = importlib.util.module_from_spec(spec); spec.loader.exec_module(cc)

ROOT = cc.ROOT

def main(argv):
    limit = None
    for a in argv:
        if a.startswith('--limit='):
            limit = int(a.split('=', 1)[1])
    pages = sorted(p for p in glob.glob(os.path.join(ROOT, '**/*.html'), recursive=True)
                   if '/node_modules/' not in p and '/.git/' not in p)
    if limit:
        pages = pages[:limit]
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(cc.PORT), '--bind', '127.0.0.1'],
                           cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    rows, fails = [], []
    try:
        for p in pages:
            res = cc.check(p)
            rel = os.path.relpath(p, ROOT)
            if res is None:
                fails.append(rel); continue
            for o in res['out']:
                rows.append({'page': rel, **o})
            if res['bands']['under2']:
                fails.append(rel)
    finally:
        srv.terminate()
    json.dump({'pages': len(pages), 'rows': rows, 'pages_with_under2': fails},
              open('/tmp/contrast_all.json', 'w'), ensure_ascii=False, indent=1)
    print('pages scanned: %d, offenders: %d, pages with text under 2:1: %d'
          % (len(pages), len(rows), len(fails)))
    g = collections.Counter((r['tag'], r['cls'], r['fg'], r['bg']) for r in rows if r['ratio'] < 2)
    print('--- under 2:1, grouped by element class and colour pair ---')
    for k, v in g.most_common(25):
        print('%5d  %s' % (v, k))
    print('--- under 2:1, pages ---')
    for f in fails[:40]:
        print('   ', f)

if __name__ == '__main__':
    main(sys.argv[1:])
