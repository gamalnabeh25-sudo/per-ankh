#!/usr/bin/env python3
"""Follow the homepage CTA, each site card and its rendered modal link in a browser.

Use BASE_URL to check an actual deployment, or omit it to serve the local tree.
--sites-only skips the king smoke test; --all-kings checks the full king grid.
Requires google-chrome and the Python websocket-client package. Fails closed.
"""
import base64, json, pathlib, subprocess, tempfile, sys, time, urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading
try:
 import websocket
except ImportError:
 raise SystemExit('GATE FAIL: click paths requires websocket-client')
args=sys.argv[1:]
if args and not args[0].startswith('--'):
 base=args.pop(0).rstrip('/')
else:
 class Handler(SimpleHTTPRequestHandler):
  def log_message(self, *args):
   pass
 root=pathlib.Path(__file__).resolve().parent
 if root.name=='build':root=root.parent
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=f'http://127.0.0.1:{server.server_port}'
if not base.startswith(('http://','https://')):
 raise SystemExit('GATE FAIL: expected a website URL')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
 with open(d+'/chrome.log','w') as log:
  proc=subprocess.Popen(['google-chrome','--headless','--no-sandbox','--disable-gpu','--remote-debugging-port=0','--user-data-dir='+d,'--window-size=1440,920','about:blank'],stderr=log)
  try:
   ep=pathlib.Path(d,'DevToolsActivePort')
   for _ in range(80):
    if ep.exists():break
    time.sleep(.05)
   port=int(ep.read_text().splitlines()[0]); target=json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json',timeout=5))[0]
   ws=websocket.create_connection(target['webSocketDebuggerUrl'],timeout=15,suppress_origin=True)
   key=0
   def call(method,**params):
    global key
    key+=1; k=key
    ws.send(json.dumps(dict(id=k,method=method,params=params)))
    while True:
     r=json.loads(ws.recv())
     if r.get('id')==k:
      if 'error' in r:raise RuntimeError(r['error'])
      return r['result']
   def js(expr,awaitPromise=False):
    r=call('Runtime.evaluate',expression=expr,returnByValue=True,awaitPromise=awaitPromise)
    if 'exceptionDetails' in r:raise RuntimeError(r['exceptionDetails'].get('text','JS failed'))
    return r['result'].get('value')
   def wait(expr):
    for _ in range(85):
     if js(expr):return
     time.sleep(.12)
    raise RuntimeError('Did not reach expected page state')
   def click(expr):
    pos=js(f'''(()=>{{const e={expr};if(!e)return null;e.scrollIntoView({{block:'center',behavior:'instant'}});const r=e.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;return e.contains(document.elementFromPoint(x,y))?[x,y]:null}})()''')
    if not pos:raise RuntimeError('Expected target hidden or covered')
    for typ,buttons in [('mousePressed',1),('mouseReleased',0)]:call('Input.dispatchMouseEvent',type=typ,x=pos[0],y=pos[1],button='left',buttons=buttons,clickCount=1)
   call('Page.enable');call('Emulation.setDeviceMetricsOverride',width=1440,height=900,deviceScaleFactor=1,mobile=False)
   opts=set(args); site_sel='#sites-details article[data-site]'; king_sel='#kingGrid article[data-king-index]'
   def home(cat, sel):
    call('Page.navigate',url=base+'/')
    wait('location.pathname==="/"&&document.readyState!=="loading"&&!!document.querySelector(".tile-kings")')
    href='#'+cat+'-details'
    click("document.querySelector("+json.dumps(f'.tile[data-section-image="{cat}"] a[href="{href}"]')+")")
    wait('document.querySelector('+json.dumps(href)+')?.getBoundingClientRect().height>0 && !!document.querySelector('+json.dumps(sel)+')')
   def page_result(expected):
    wait('document.readyState!=="loading"&&location.pathname!=="/"&&!!document.querySelector("h1")')
    return js("""(()=>{const n=performance.getEntriesByType('navigation')[0];return {href:location.href,path:location.pathname,status:n?.responseStatus,redirects:n?.redirectCount,h1:document.querySelector('h1')?.textContent.trim(),body:document.body.innerText.trim().length}})()""")
   redirect=0; failed=[]; sites_ok=0; kings_ok=0
   home('sites',site_sel)
   count=js('document.querySelectorAll('+json.dumps(site_sel)+').length'); assert count and count>0
   for i in range(count):
    try:
     if i:home('sites',site_sel)
     q='document.querySelectorAll('+json.dumps(site_sel)+')['+str(i)+']'
     label=js(q+'.querySelector("h3").innerText'); slug=js('DATA.sites['+q+'.dataset.site][7]')
     click(q)
     wait('document.querySelector("#detailOverlay")?.classList.contains("show")')
     a=js("""(()=>{const e=document.querySelector('#detailOverlay a.detail-site-page[href]');return e?[e.getAttribute('href'),e.target||'_self']:null})()""")
     if not (a and slug and a[0]=='/sites/'+slug+'/' and a[1]=='_self'):
      raise RuntimeError('missing real same-tab site link for '+label+' observed='+repr(a)+' slug='+repr(slug))
     click('document.querySelector("#detailOverlay a.detail-site-page")')
     p=page_result(a[0]); moved=p['href']!=base+a[0] or p.get('redirects',0)>0
     if moved:redirect+=1; raise RuntimeError('unexpected redirect '+str(p))
     if not(p.get('status')==200 and p['h1']==label and p['body']>100):raise RuntimeError('bad destination '+str(p))
     sites_ok+=1;print('SITE OK',label,p['status'],p['href'],flush=True)
    except Exception as error:
     failed.append(f'site[{i}]: {error}');print('FAIL',failed[-1],flush=True)
   if '--sites-only' not in opts:
    home('kings',king_sel);n=js('document.querySelectorAll('+json.dumps(king_sel)+').length');assert n and n>0
    ids=range(n) if '--all-kings' in opts else [0]
    for i in ids:
     try:
      if i:home('kings',king_sel)
      q='document.querySelectorAll('+json.dumps(king_sel)+')['+str(i)+']'
      target=js('DATA.kings[Number('+q+'.dataset.kingIndex)].fullPage')
      if not target or not target.startswith('/kings/'):raise RuntimeError('missing king destination in data')
      click(q); p=page_result(target); moved=p['href']!=base+target or p.get('redirects',0)>0
      if moved:redirect+=1;raise RuntimeError('unexpected king redirect '+str(p))
      if not(p.get('status')==200 and p['h1'] and p['body']>100):raise RuntimeError('bad king destination '+str(p))
      kings_ok+=1; print('KING OK',p['h1'],p['status'],p['href'],flush=True)
     except Exception as error:failed.append(f'king[{i}]: {error}');print('FAIL',failed[-1],flush=True)
   print(json.dumps({'site_cards_clicked':count,'sites_200_content':sites_ok,'kings_200_content':kings_ok,'redirects':redirect,'failures':len(failed)},ensure_ascii=False),flush=True)
   sys.exit(1 if failed else 0)
  finally:proc.terminate();proc.wait(timeout=6)
