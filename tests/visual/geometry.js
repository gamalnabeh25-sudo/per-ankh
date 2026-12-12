// Dump the layout box of every element on a page, so two trees can be compared exactly.
const puppeteer = require('puppeteer-core');
const BASE = process.env.BASE || 'http://127.0.0.1:8099/';
const PAGES = (process.env.PAGES || 'index.html').split(',');
const WIDTHS = [390, 1440];
(async () => {
  const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--hide-scrollbars'] });
  const out = {};
  for (const p of PAGES) for (const w of WIDTHS) {
    const page = await browser.newPage();
    await page.setCacheEnabled(false);
    await page.setViewport({ width: w, height: 900 });
    try { await page.goto(BASE + p, { waitUntil: 'load', timeout: 45000 }); } catch (e) {}
    await new Promise(r => setTimeout(r, 1500));
    out[`${p}@${w}`] = await page.evaluate(() => [...document.querySelectorAll('*')].map(e => {
      const r = e.getBoundingClientRect();
      return [e.tagName, (e.className || '').toString().slice(0, 40), Math.round(r.x), Math.round(r.y + window.scrollY), Math.round(r.width), Math.round(r.height)];
    }));
    await page.close();
  }
  require('fs').writeFileSync(process.env.OUT || 'geometry.json', JSON.stringify(out));
  await browser.close();
})();
