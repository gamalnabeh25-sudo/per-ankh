// One deterministic screenshot.
//
// Chrome's own --screenshot flag shoots when its virtual time budget expires,
// which is before a 230 KB hero has always finished downloading: the same page
// then alternates between a shot with the image and one without, and the check
// reports a change that never happened. This waits for load, turns animations
// off and gives the images a moment to paint. It does not wait on img.decode()
// for every image: an image below the fold that has not been requested never
// resolves, and the capture hangs instead of failing.
const puppeteer = require('puppeteer-core');

(async () => {
  const [url, width, height, out] = process.argv.slice(2);
  const browser = await puppeteer.launch({
    executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--hide-scrollbars'],
  });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: Number(width), height: Number(height), deviceScaleFactor: 1 });
    await page.goto(url, { waitUntil: 'load', timeout: 60000 });
    await page.addStyleTag({ content: '*,*::before,*::after{animation:none!important;transition:none!important}' });
    await new Promise((r) => setTimeout(r, 1500));
    await page.evaluate(() => window.scrollTo(0, 0));
    await new Promise((r) => setTimeout(r, 200));
    await page.screenshot({ path: out });
  } finally {
    await browser.close();
  }
})();
