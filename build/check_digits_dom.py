#!/usr/bin/env python3
"""Arabic-Indic digits in the page a reader actually gets, after the scripts run.

check_digits.py reads pages, data and scripts. That is not enough: the museum hall
shipped Arabic-Indic measurements in labels written by app_museum.js while every
file the gate read said 0. This opens the built page in a browser, takes the DOM
after the scripts have run, and counts the digits in its visible text.

  python3 build/check_digits_dom.py                 # the sample below
  python3 build/check_digits_dom.py path/one path/two
"""
import os, re, subprocess, sys, time, http.server, socketserver, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIGIT = re.compile(r'[\u0660-\u0669]')
SAMPLE = [
    'museum/hall/index.html',
    'kings/019-khwfw/interior/index.html',
    '3d/djoser-interior/index.html',
    'kings/001-narmr/index.html',
    'kings/069-rmsys-alawl/index.html',
    'kings/087-awsrkwn-althany/index.html',
    'kings/014-zwsr/index.html',
    'kings/030-wnys/index.html',
]
PORT = 8931


def serve():
    os.chdir(ROOT)
    handler = http.server.SimpleHTTPRequestHandler
    handler.log_message = lambda *a, **k: None
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def dom(path):
    url = 'http://127.0.0.1:%d/%s' % (PORT, path)
    return subprocess.run(
        ['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
         '--virtual-time-budget=8000', '--dump-dom', url],
        capture_output=True, text=True, timeout=120).stdout


def main(argv):
    paths = argv or SAMPLE
    httpd = serve()
    time.sleep(0.5)
    bad = 0
    try:
        for p in paths:
            if not os.path.exists(os.path.join(ROOT, p)):
                print('SKIP %-52s not on this tree' % p)
                continue
            h = dom(p)
            if not h.strip():
                print('FAIL %-52s the browser returned an empty DOM, so nothing was measured' % p)
                bad += 1
                continue
            text = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S | re.I)
            text = re.sub(r'<[^>]*>', ' ', text)
            hits = DIGIT.findall(text)
            if hits:
                print('FAIL %-52s %d Arabic-Indic digit(s) in the rendered text' % (p, len(hits)))
                bad += 1
            else:
                print('ok   %-52s 0 in the rendered text' % p)
    finally:
        httpd.shutdown()
    print('digits after JS: %d page(s) checked, %d with Arabic-Indic digits' % (len(paths), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
