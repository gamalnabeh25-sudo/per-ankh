/* Kill-switch test: with the worker installed and controlling, copy build/sw-kill.js over
 * sw.js, reload twice, and check that the worker is gone and the caches are empty.
 *   SRV_PID=$(cat /tmp/srv.pid) node build/check_pwa_kill.js
 */
const puppeteer = require('/home/sandbox/pa/node_modules/puppeteer-core');
const fs = require('fs');
const BASE = 'http://127.0.0.1:8811';
const SW = '/home/sandbox/pwa/sw.js';
const KILL = '/home/sandbox/pwa/build/sw-kill.js';

(async () => {
  const browser = await puppeteer.launch({
    executablePath: '/usr/bin/google-chrome', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage']
  });
  const page = await browser.newPage();
  await page.goto(BASE + '/', { waitUntil: 'load' });
  await page.evaluate(() => navigator.serviceWorker.ready);
  await page.reload({ waitUntil: 'load' });

  const before = await page.evaluate(async () => ({
    controller: !!navigator.serviceWorker.controller,
    caches: (await caches.keys()).length
  }));
  console.log('BEFORE: controller=' + before.controller + ' caches=' + before.caches);

  const original = fs.readFileSync(SW, 'utf8');
  fs.writeFileSync(SW, fs.readFileSync(KILL, 'utf8'));

  // A browser holds the worker script for up to 24 h unless the update check revalidates it.
  // In production the deploy changes the bytes and Vercel answers max-age=0, must-revalidate;
  // here the update is forced, which is the same check the browser would make on its own.
  await page.evaluate(async () => {
    const rs = await navigator.serviceWorker.getRegistrations();
    await Promise.all(rs.map(r => r.update()));
  });
  for (let i = 0; i < 3; i++) {
    await page.goto(BASE + '/', { waitUntil: 'load' });
    await new Promise(r => setTimeout(r, 900));
  }

  const after = await page.evaluate(async () => ({
    controller: !!navigator.serviceWorker.controller,
    caches: (await caches.keys()).length,
    regs: (await navigator.serviceWorker.getRegistrations()).length
  }));
  console.log('AFTER: controller=' + after.controller + ' caches=' + after.caches
              + ' registrations=' + after.regs);

  // the real proof: with the kill switch in place, a page visited earlier must NOT come out
  // of a cache — the server is dead and the navigation must fail, not resolve from storage.
  require('child_process').execSync('kill ' + process.env.SRV_PID);
  await new Promise(r => setTimeout(r, 400));
  let offlineResult;
  try {
    await page.goto(BASE + '/beliefs/', { waitUntil: 'domcontentloaded', timeout: 8000 });
    offlineResult = 'served from cache (BAD)';
  } catch (e) {
    offlineResult = 'failed as expected (no cache)';
  }
  console.log('AFTER kill, offline navigation:', offlineResult);

  // a page that must now be a plain network fetch
  const status = await page.goto(BASE + '/beliefs/', { waitUntil: 'domcontentloaded' })
    .then(r => r.status()).catch(() => 'ERR');
  console.log('AFTER: /beliefs/ status=' + status);

  fs.writeFileSync(SW, original);
  await browser.close();
})().catch(e => { console.error('KILL TEST FAILED:', e); process.exit(1); });
