// One page's weight, on a named connection profile, with cache off.
const puppeteer = require('puppeteer-core');

const PROFILES = {
  slow3g: { downloadThroughput: 400 * 1024 / 8, uploadThroughput: 400 * 1024 / 8, latency: 400 },
  slow4g: { downloadThroughput: 1.6 * 1024 * 1024 / 8, uploadThroughput: 750 * 1024 / 8, latency: 150 },
  none: null,
};

(async () => {
  const base = process.env.BASE_URL || 'https://per-ankh-egypt.vercel.app';
  const profile = process.env.PROFILE || 'none';
  const paths = process.argv.slice(2);
  const browser = await puppeteer.launch({
    executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const out = [];
  try {
    for (const path of paths) {
      const page = await browser.newPage();
      await page.setCacheEnabled(false);
      await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2 });
      const cdp = await page.target().createCDPSession();
      await cdp.send('Network.enable');
      await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
      if (PROFILES[profile]) await cdp.send('Network.emulateNetworkConditions', Object.assign({ offline: false }, PROFILES[profile]));
      await page.goto(base + path + '?cb=' + Date.now(), { waitUntil: 'load', timeout: 120000 });
      const first = await page.evaluate(() => {
        const nav = performance.getEntriesByType('navigation')[0] || {};
        const res = performance.getEntriesByType('resource');
        const by = {};
        for (const r of res) {
          const k = (r.name.match(/\.(webp|jpe?g|png|woff2?|css|js)(\?|$)/) || [, 'other'])[1];
          by[k] = (by[k] || 0) + (r.transferSize || 0);
        }
        const paints = {};
        for (const e of performance.getEntriesByType('paint')) paints[e.name] = Math.round(e.startTime);
        return {
          doc: nav.transferSize || 0,
          res: res.reduce((a, r) => a + (r.transferSize || 0), 0),
          by, requests: res.length,
          fcp: paints['first-contentful-paint'] || null,
        };
      });
      await page.evaluate(async () => {
        for (let y = 0; y < document.body.scrollHeight; y += 800) {
          window.scrollTo(0, y);
          await new Promise((r) => setTimeout(r, 110));
        }
        window.scrollTo(0, document.body.scrollHeight);
        await new Promise((r) => setTimeout(r, 2000));
      });
      // Named components: a URL pattern and the bytes it accounts for, so a line
      // item like the hidden king cards can be watched on its own.
      const components = JSON.parse(process.env.COMPONENTS || '[]');
      const full = await page.evaluate((components) => {
        const nav = performance.getEntriesByType('navigation')[0] || {};
        const res = performance.getEntriesByType('resource');
        const by = {};
        for (const r of res) {
          const k = (r.name.match(/\.(webp|jpe?g|png|woff2?|css|js)(\?|$)/) || [, 'other'])[1];
          by[k] = (by[k] || 0) + (r.transferSize || 0);
        }
        const comps = {};
        for (const c of components) {
          const re = new RegExp(c.pattern);
          comps[c.name] = res.filter((r) => re.test(r.name)).reduce((a, r) => a + (r.transferSize || 0), 0);
        }
        return { total: (nav.transferSize || 0) + res.reduce((a, r) => a + (r.transferSize || 0), 0), by, requests: res.length, comps };
      }, components);
      out.push({
        path, profile,
        first_load_bytes: first.doc + first.res,
        first_load_requests: first.requests,
        first_load_fcp_ms: first.fcp,
        full_scroll_bytes: full.total,
        full_scroll_requests: full.requests,
        by_type: full.by,
        components: full.comps,
      });
      await page.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify(out, null, 1));
})();
