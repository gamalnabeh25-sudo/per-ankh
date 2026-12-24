/* Live check for the installed app, run AFTER a deploy.
 *
 *   node build/check_pwa_live.js https://per-ankh-egypt.vercel.app
 *
 * Three phases, because the risks are different:
 *  1. online: five pages from five families open, and the worker takes control;
 *  2. offline: the same five open again with the host unresolvable — a DNS map that fails is
 *     a real offline, unlike Chrome's emulation, which the worker's own fetches can bypass;
 *  3. freshness: the HTML the worker returns is byte-identical to a no-store fetch of the
 *     same URL, which is what a deploy changes. Run it again after the next publish: if the
 *     worker were serving a cached page, the two would differ.
 *
 * A persistent profile is used so phase 2 inherits phase 1's worker and cache.
 */
const puppeteer = require('/home/sandbox/pa/node_modules/puppeteer-core');
const crypto = require('crypto');
const BASE = (process.argv[2] || 'https://per-ankh-egypt.vercel.app').replace(/\/$/, '');
const HOST = new URL(BASE).host;
const PROFILE = '/tmp/pa-pwa-profile';
const PAGES = ['/', '/kings/001-narmr/', '/beliefs/maat-judgement/', '/sites/01-hdbh-algyzh/', '/library/'];

function launch(offline) {
  const args = ['--no-sandbox', '--disable-dev-shm-usage', '--user-data-dir=' + PROFILE];
  if (offline) args.push('--host-resolver-rules=MAP ' + HOST + ' ~NOTFOUND');
  return puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args });
}

(async () => {
  // phase 1 — online
  let browser = await launch(false);
  let page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  for (const p of PAGES) {
    await page.goto(BASE + p, { waitUntil: 'load' });
    console.log('ONLINE  ' + p + '  title=' + JSON.stringify((await page.title()).slice(0, 40)));
  }
  await page.evaluate(() => navigator.serviceWorker.ready);
  await page.reload({ waitUntil: 'load' });
  const ctl = await page.evaluate(() => !!navigator.serviceWorker.controller);
  const caches = await page.evaluate(async () => (await caches.keys()).join(','));
  console.log('WORKER controls=' + ctl + ' caches=' + caches);

  // phase 3 — freshness, while online
  const fresh = await page.evaluate(async (url) => {
    const direct = await fetch(url, { cache: 'no-store' }).then(r => r.text());
    const viaSw = await fetch(url).then(r => r.text());
    const h = s => { let x = 0; for (let i = 0; i < s.length; i++) x = (x * 31 + s.charCodeAt(i)) | 0; return x; };
    return { same: h(direct) === h(viaSw), directLen: direct.length, swLen: viaSw.length };
  }, BASE + PAGES[1]);
  console.log('FRESHNESS same-bytes=' + fresh.same + ' (direct ' + fresh.directLen + ' vs worker ' + fresh.swLen + ')');
  console.log('PAGE errors=' + errors.length);
  await browser.close();

  // phase 2 — offline, same profile
  browser = await launch(true);
  page = await browser.newPage();
  for (const p of PAGES) {
    let line;
    try {
      await page.goto(BASE + p, { waitUntil: 'domcontentloaded', timeout: 15000 });
      const t = await page.title();
      const off = await page.evaluate(() => document.body.innerText.includes('لا يوجد اتصال'));
      line = 'title=' + JSON.stringify(t.slice(0, 40)) + (off ? '  -> OFFLINE PAGE' : '  -> from cache');
    } catch (e) {
      line = 'FAILED ' + e.message.slice(0, 50);
    }
    console.log('OFFLINE ' + p + '  ' + line);
  }
  try {
    await page.goto(BASE + '/kings/150-unknown-page/', { waitUntil: 'domcontentloaded', timeout: 10000 });
    const off = await page.evaluate(() => document.body.innerText.includes('لا يوجد اتصال'));
    console.log('OFFLINE unvisited page -> ' + (off ? 'offline.html (correct)' : 'something else'));
  } catch (e) {
    console.log('OFFLINE unvisited page -> navigation failed: ' + e.message.slice(0, 50));
  }
  await browser.close();
})().catch(e => { console.error('LIVE CHECK FAILED:', e); process.exit(1); });
