/* Regenerate the web-only image from the same canonical SVG as the README. */
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright-core');

(async () => {
  const assets = path.resolve(__dirname, '../docs/assets');
  const source = fs.readFileSync(path.join(assets, 'taste-engraving.svg'));
  const hash = buffer => createHash('sha256').update(buffer).digest('hex');
  if (!process.env.CHROMIUM_PATH) throw new Error('Set CHROMIUM_PATH to a Chromium executable');
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH, args: ['--no-sandbox'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 620, height: 452 } });
    await page.setContent('<style>body{margin:0}svg{width:620px;height:452px}</style>' + source.toString('utf8'));
    await page.locator('svg image').waitFor();
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const cdp = await page.context().newCDPSession(page);
    const image = await cdp.send('Page.captureScreenshot', {
      format: 'webp', quality: 90, clip: { x: 0, y: 0, width: 620, height: 452, scale: 1 },
    });
    const bytes = Buffer.from(image.data, 'base64');
    fs.writeFileSync(path.join(assets, 'taste-engraving.webp'), bytes);
    fs.writeFileSync(path.join(__dirname, 'gallery-engraving.sha256'),
      hash(source) + '  docs/assets/taste-engraving.svg\n' + hash(bytes) + '  docs/assets/taste-engraving.webp\n');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
