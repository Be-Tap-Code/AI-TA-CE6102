// Render a 1920x1080 HTML still to PNG.   node render_still.js stills/architecture.html build/architecture.png
const { chromium } = require("playwright");
const path = require("path");

const CHROME = path.join(process.env.LOCALAPPDATA, "ms-playwright", "chromium-1260", "chrome-win64", "chrome.exe");

(async () => {
  const [src, out] = process.argv.slice(2);
  const browser = await chromium.launch({ executablePath: CHROME });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto("file:///" + path.resolve(src).replace(/\\/g, "/"), { waitUntil: "networkidle" });
  await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 15000 });
  await page.screenshot({ path: out });
  await browser.close();
  console.log("wrote", out);
})().catch((e) => { console.error(e); process.exit(1); });
