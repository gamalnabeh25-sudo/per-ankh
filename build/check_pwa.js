/* Run with a server on :8811 and SRV_PID set:
 *   (python3 -m http.server 8811 --bind 127.0.0.1 & echo $! >/tmp/srv.pid); sleep 1
 *   SRV_PID=$(cat /tmp/srv.pid) node build/check_pwa.js
 * It stops that server itself, because Chrome's offline emulation does not reach the
 * service worker's own fetches: only a dead server is offline. */
const puppeteer = require('/home/sandbox/pa/node_modules/puppeteer-core');
const fs = require('fs');
const BASE = 'http://127.0.0.1:8811';
const out = [];
function log(...a) { const s = a.join(' '); out.push(s); console.log(s); }

(async () => {
  const browser = await puppeteer.launch({
    executablePath: '/usr/bin/google-chrome',
    headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage']
  });
  const page = await browser.newPage();
  const consoleErrors = [];
  page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  const pageErrors = [];
  page.on('pageerror', e => pageErrors.push(String(e)));

  await page.goto(BASE + '/', { waitUntil: 'load' });

  // 1. manifest: what Chrome parsed, and its errors
  const cdp = await page.target().createCDPSession();
  const man = await cdp.send('Page.getAppManifest');
  log('MANIFEST url:', man.url || '(none)');
  const errs = man.errors || [];
  log('MANIFEST errors:', errs.length);
  errs.forEach(e => log('   -', e.message, e.critical ? '(critical)' : ''));
  if (man.parsed) {
    const p = man.parsed;
    log('MANIFEST raw keys:', Object.keys(p).join(','));
    log('MANIFEST raw:', JSON.stringify(p).slice(0, 400));
    log('MANIFEST parsed: name=' + p.name + ' | short_name=' + p.short_name + ' | display=' + p.display
        + ' | start_url=' + p.start_url + ' | scope=' + p.scope + ' | theme=' + p.theme_color
        + ' | background=' + p.background_color + ' | dir=' + p.dir + ' | lang=' + p.lang);
    log('MANIFEST icons:', (p.icons || []).map(i => `${i.sizes} ${i.purpose || 'any'} ${i.src.split('/').pop()}`).join(' | '));
  }

  // 2. installability (Chrome's own verdict)
  try {
    const inst = await cdp.send('Page.getInstallabilityErrors');
    log('INSTALLABILITY errors:', (inst.installabilityErrors || []).length);
    (inst.installabilityErrors || []).forEach(e => log('   -', e.errorId, e.errorArguments || ''));
  } catch (e) { log('INSTALLABILITY: not exposed by this Chrome'); }

  // 3. service worker
  const sw = await page.evaluate(async () => {
    if (!('serviceWorker' in navigator)) return { ok: false, why: 'no api' };
    const r = await navigator.serviceWorker.ready;
    return { ok: !!r.active, scope: r.scope, state: r.active && r.active.state };
  });
  log('SERVICE WORKER:', JSON.stringify(sw));
  const controlled = await page.evaluate(() => !!navigator.serviceWorker.controller);
  log('SW controls the page (after first load):', controlled);

  // A first load registers the worker but is not controlled by it; one reload makes the
  // difference between testing the worker and testing nothing.
  await page.reload({ waitUntil: 'load' });
  log('SW controls the page (after reload):', await page.evaluate(() => !!navigator.serviceWorker.controller));

  // 4. freshness: change the served HTML, then navigate again while online
  const p = '/beliefs/index.html';
  const abs = '/home/sandbox/pwa' + p;
  const before = fs.readFileSync(abs, 'utf8');
  const marker = 'PWA-FRESHNESS-MARKER-24DEC';
  fs.writeFileSync(abs, before.replace('</body>', `<p>${marker}</p></body>`));
  await page.goto(BASE + '/beliefs/', { waitUntil: 'load' });
  const seen = await page.evaluate(m => document.body.innerText.includes(m), marker);
  log('FRESHNESS: new content after an online navigation =', seen);
  fs.writeFileSync(abs, before);

  // 5. offline: a page never visited must land on offline.html.
  // Chrome's offline emulation applies to the page target; the worker's own fetches run in
  // another target and keep going. So the server is actually stopped: that is offline.
  require('child_process').execSync('kill ' + process.env.SRV_PID);
  await new Promise(r => setTimeout(r, 400));
  await cdp.send('Network.clearBrowserCache');
  let offlineText = '';
  try {
    await page.goto(BASE + '/kings/002-hwr-aha/', { waitUntil: 'domcontentloaded', timeout: 15000 });
    offlineText = await page.evaluate(() => document.body.innerText.slice(0, 80));
  } catch (e) { offlineText = 'navigation error: ' + e.message.slice(0, 60); }
  log('OFFLINE (unvisited page):', JSON.stringify(offlineText.replace(/\s+/g, ' ').trim()));
  const offlineTitle = await page.title().catch(() => '');
  log('OFFLINE title:', JSON.stringify(offlineTitle));

  // 6. offline: a page visited before must still open from cache
  let cachedOk = false;
  try {
    await page.goto(BASE + '/beliefs/', { waitUntil: 'domcontentloaded', timeout: 15000 });
    cachedOk = await page.evaluate(() => document.title.length > 0 && !document.body.innerText.includes('لا يوجد اتصال'));
  } catch (e) { cachedOk = false; }
  log('OFFLINE (visited page served from cache):', cachedOk);

  log('CONSOLE errors:', consoleErrors.length, consoleErrors.slice(0, 3).join(' | '));
  log('PAGE errors:', pageErrors.length, pageErrors.slice(0, 2).join(' | '));

  await browser.close();
  fs.writeFileSync('/tmp/pwa-test-result.txt', out.join('\n'));
})().catch(e => { console.error('TEST FAILED:', e); process.exit(1); });
