// Gamut ships Node Playwright and a standalone Chromium executable.
// Use a private recorder path because the image's browser and playwright-core
// can be installed by different releases that expect different recorder builds.
const fs = require('node:fs');
const path = require('node:path');
const [core, browserPath, recorder, scratch, cache] = process.argv.slice(2);
const { html, steps, viewport } = JSON.parse(fs.readFileSync(0, 'utf8'));
const { browsers } = require(path.join(core, 'browsers.json'));
const revision = browsers.find(entry => entry.name === 'ffmpeg').revision;
const bin = path.join(cache, 'ffmpeg-' + revision);
fs.mkdirSync(bin);
fs.symlinkSync(recorder, path.join(bin, process.platform === 'darwin' ? 'ffmpeg-mac' : 'ffmpeg-linux'));
process.env.PLAYWRIGHT_BROWSERS_PATH = cache;

async function capture() {
  const { chromium } = require(core);
  const browser = await chromium.launch({ executablePath: browserPath });
  try {
    const context = await browser.newContext({
      viewport, offline: true, serviceWorkers: 'block', acceptDownloads: false,
      recordVideo: { dir: scratch, size: viewport },
    });
    await context.route('**/*', route => route.abort());
    const page = await context.newPage();
    const opened = performance.now();
    page.setDefaultTimeout(5000);
    await page.setContent(html);
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => new Promise(resolve =>
      requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const video = page.video();
    const start = performance.now();
    for (const [index, step] of steps.entries()) {
      try {
        if (step.click) await page.locator(step.click).click();
        const proof = page.locator(step.show);
        await proof.waitFor({ state: 'visible' });
        await proof.evaluate(el => new Promise((resolve, reject) => {
          const observer = new IntersectionObserver(([entry]) => {
            if (entry.intersectionRatio > 0) {
              observer.disconnect();
              clearTimeout(timer);
              resolve();
            }
          });
          const timer = setTimeout(() => {
            observer.disconnect();
            reject(new Error('Target outside the viewport'));
          }, 5000);
          observer.observe(el);
        }));
        await page.waitForTimeout((step.hold ?? 1) * 1000);
        if (context.pages().length !== 1 || page.url().split('#')[0] !== 'about:blank')
          throw new Error('Only single-page demos are supported');
      } catch (error) {
        throw new Error(`step ${index + 1} (${step.click || ''} → ${step.show}): ${error.message}`);
      }
    }
    const seconds = (performance.now() - start) / 1000;
    await context.close();
    process.stdout.write(JSON.stringify({ clip: await video.path(), setup: (start - opened) / 1000, seconds }));
  } finally {
    await browser.close();
  }
}

capture().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
