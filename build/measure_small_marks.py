import base64, json, pathlib, subprocess, tempfile, threading, time, urllib.request, urllib.parse, sys, os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import websocket

ROOT = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '/tmp/small_marks.json')
STATE = json.loads(OUT.read_text()) if OUT.exists() else {'done': {}, 'pages': {}}
SKIP_EXT = ('.png','.jpg','.jpeg','.webp','.gif','.svg','.mp3','.mp4','.woff2','.woff','.ttf','.ico')

class H(SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p.lower().endswith(SKIP_EXT):
            self.send_response(204); self.end_headers(); return
        local = ROOT / p.lstrip('/')
        if local.is_dir(): local = local / 'index.html'
        if local.is_file():
            data = local.read_bytes()
            ct = 'text/html; charset=utf-8' if local.suffix=='.html' else ('text/css; charset=utf-8' if local.suffix=='.css' else 'application/javascript; charset=utf-8' if local.suffix=='.js' else 'application/octet-stream')
            self.send_response(200); self.send_header('Content-Type',ct); self.send_header('Content-Length',str(len(data))); self.end_headers()
            try: self.wfile.write(data)
            except BrokenPipeError: pass
            return
        self.send_response(404); self.end_headers()

srv = ThreadingHTTPServer(('127.0.0.1',0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_port
d = tempfile.mkdtemp(); log = open(d+'/c.log','w')
proc = subprocess.Popen(['google-chrome','--headless=new','--no-sandbox','--disable-gpu','--hide-scrollbars','--blink-settings=imagesEnabled=false','--remote-debugging-port=0','--user-data-dir='+d,'--window-size=1440,900','about:blank'], stderr=log)
ep = pathlib.Path(d,'DevToolsActivePort')
for _ in range(200):
    if ep.exists(): break
    time.sleep(.05)
port = int(ep.read_text().splitlines()[0])
tgt = json.load(urllib.request.urlopen('http://127.0.0.1:%d/json'%port, timeout=5))[0]
ws = websocket.create_connection(tgt['webSocketDebuggerUrl'], timeout=60, suppress_origin=True)
key = 0
def call(m,**p):
    global key
    key += 1; k = key
    ws.send(json.dumps({'id':k,'method':m,'params':p}))
    while True:
        r = json.loads(ws.recv())
        if r.get('id')==k:
            if 'error' in r: raise RuntimeError(r['error'])
            return r['result']
def js(e):
    r = call('Runtime.evaluate', expression=e, returnByValue=True)
    if 'exceptionDetails' in r: raise RuntimeError(str(r['exceptionDetails'])[:200])
    return r['result'].get('value')

MEASURE = r'''(()=>{
 const t=/[\u064B-\u0652\u0670]/;
 const out={small:0, big:0, els:{}, st:[], bt:[]};
 const w=document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {acceptNode:n=>t.test(n.nodeValue)?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT});
 let n;
 while(n=w.nextNode()){
   const el=n.parentElement; if(!el) continue;
   const fs=parseFloat(getComputedStyle(el).fontSize)||0;
   const cnt=(n.nodeValue.match(/[\u064B-\u0652\u0670]/g)||[]).length;
   if(fs<13.5){ out.small+=cnt; if(out.st.length<100000) out.st.push(n.nodeValue); const k=el.tagName.toLowerCase()+(el.className&&typeof el.className==='string'?'.'+el.className.trim().split(/\s+/).slice(0,2).join('.'):''); out.els[k]=(out.els[k]||0)+cnt; }
   else { out.big+=cnt; if(out.bt.length<100000) out.bt.push(n.nodeValue); }
 }
 return out;})()'''

call('Page.enable')
call('Emulation.setDeviceMetricsOverride', width=1440, height=900, deviceScaleFactor=1, mobile=False)
files = sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob('index.html'))
pages = ['/' + f.replace('index.html', '') for f in files]
t0 = time.time()
for i, rel in enumerate([p for p in pages if p in set(os.environ.get('ONLY','').split(','))] if os.environ.get('ONLY') else pages):
    if rel in STATE['pages']: continue
    if time.time() - t0 > 95: print('TIME CAP at', i, 'of', len(pages), flush=True); break
    try:
        call('Page.navigate', url=BASE + rel)
        for _ in range(60):
            if js('document.readyState!=="loading"'): break
            time.sleep(.05)
        r = js(MEASURE)
        STATE['pages'][rel] = r
    except Exception as e:
        STATE['pages'][rel] = {'error': str(e)[:120]}
    if i % 20 == 0:
        OUT.write_text(json.dumps(STATE))
        print('…', i, rel, flush=True)
OUT.write_text(json.dumps(STATE))
tot_s = sum(v.get('small',0) for v in STATE['pages'].values() if isinstance(v,dict))
tot_b = sum(v.get('big',0) for v in STATE['pages'].values() if isinstance(v,dict))
pg_s = sum(1 for v in STATE['pages'].values() if isinstance(v,dict) and v.get('small',0)>0)
print('DONE pages', len(STATE['pages']), 'small_marks', tot_s, 'big_marks', tot_b, 'pages_with_small', pg_s, flush=True)
proc.terminate()
