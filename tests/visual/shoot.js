// Full-page screenshots of the key page types at phone and desktop widths.
// Usage: node tests/visual/shoot.js <outdir> [pages-csv]
const puppeteer = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const BASE = process.env.BASE || 'http://127.0.0.1:8099/';
const DEFAULT_PAGES = [
  'index.html',
  'kings/index.html',
  'kings/019-khwfw/index.html',
  'kings/014-zwsr/index.html',
  'beliefs/divinities/index.html',
  'beliefs/maat/index.html',
  'sites/01-hdbh-algyzh/index.html',
  'eras/03-aldwlh-alqdymh/index.html',
  'references/index.html',
  'library/index.html',
];
const WIDTHS = [390, 1440];
(async () => {
  const outdir = process.argv[2] || 'shots';
  const pages = process.argv[3] ? process.argv[3].split(',') : DEFAULT_PAGES;
  fs.mkdirSync(outdir, { recursive: true });
  const browser = await puppeteer.launch({
    executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--hide-scrollbars', '--force-color-profile=srgb'],
  });
  for (const p of pages) for (const w of WIDTHS) {
    const page = await browser.newPage();
    await page.setCacheEnabled(false);
    await page.setViewport({ width: w, height: 900, deviceScaleFactor: 1 });
    try { await page.goto(BASE + p, { waitUntil: 'load', timeout: 45000 }); } catch (e) {}
    await page.evaluate(async () => {
      const step = window.innerHeight * 0.8;
      for (let y = 0; y < document.body.scrollHeight; y += step) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 100)); }
      window.scrollTo(0, 0); await new Promise(r => setTimeout(r, 600));
    });
    const name = p.replace(/\/index\.html$/, '').replace(/[\/.]/g, '_').replace(/^_+|_+$/g, '') || 'home';
    const file = path.join(outdir, `${name}@${w}.png`);
    await page.screenshot({ path: file, fullPage: true });
    const h = await page.evaluate(() => document.body.scrollHeight);
    console.log(`${file}  (${h}px tall)`);
    await page.close();
  }
  await browser.close();
})();
