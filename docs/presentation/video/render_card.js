// Render a 1920x1080 title card (transition) to MP4, frame by frame for sharp text.
//   node render_card.js "Tiered|Hints" out.mp4 [--sub "Rubric: tiered hints (5 pts)"] [--secs 2.5]
// The word after "|" gets the gradient; words are separated by spaces, the gradient word by "|".
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs");
const path = require("path");
const os = require("os");

const CHROME = path.join(process.env.LOCALAPPDATA, "ms-playwright", "chromium-1260", "chrome-win64", "chrome.exe");
const FFMPEG = process.env.FFMPEG || "C:\\ffmpeg\\ffmpeg.exe";
const FPS = 30;

function args() {
  const a = process.argv.slice(2);
  const opt = { title: a[0], out: a[1], sub: "", secs: 2.5 };
  for (let i = 2; i < a.length; i++) {
    if (a[i] === "--sub") opt.sub = a[++i];
    if (a[i] === "--secs") opt.secs = parseFloat(a[++i]);
  }
  return opt;
}

function html(title, sub, secs) {
  // "Tiered|Hints" -> before "Tiered", gradient "Hints"; "AI TA for|AI CUP|2026" -> before, gradient, after
  const [before = "", grad = "", after = ""] = title.split("|");
  const words = [
    ...before.trim().split(/\s+/).filter(Boolean).map((w) => ({ w, g: false })),
    ...(grad.trim() ? [{ w: grad.trim(), g: true }] : []),
    ...after.trim().split(/\s+/).filter(Boolean).map((w) => ({ w, g: false })),
  ];
  const spans = words
    .map((x, i) => `<span class="w${x.g ? " g" : ""}" style="animation-delay:${0.15 + i * 0.12}s">${x.w}</span>`)
    .join(" ");
  return `<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@600&display=swap" rel="stylesheet">
<style>
  html,body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#030406}
  .bg{position:absolute;inset:0;
    background:
      radial-gradient(1100px 700px at 0% 0%, rgba(20,60,120,.45), transparent 60%),
      radial-gradient(900px 600px at 100% 0%, rgba(10,70,60,.35), transparent 60%),
      radial-gradient(1000px 700px at 0% 100%, rgba(60,20,70,.30), transparent 60%),
      radial-gradient(900px 600px at 100% 100%, rgba(10,50,60,.25), transparent 60%), #030406;}
  .grid{position:absolute;inset:0;opacity:.55;
    background-image:linear-gradient(rgba(255,255,255,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.045) 1px,transparent 1px);
    background-size:160px 165px;background-position:0 87px;}
  .wrap{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;
    font-family:Poppins,"Segoe UI",Arial,sans-serif;animation:out .35s ease-in ${secs - 0.35}s forwards}
  h1{margin:0;font-size:104px;font-weight:600;letter-spacing:-1px;color:#fff}
  .w{display:inline-block;opacity:0;transform:translateY(28px);filter:blur(10px);animation:in .7s cubic-bezier(.2,.8,.2,1) forwards}
  .g{background:linear-gradient(90deg,#FFD34E 0%,#E8A9A0 45%,#C86BFF 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
  .sub{margin-top:28px;font-size:30px;color:rgba(255,255,255,.55);opacity:0;animation:in .6s ease-out .75s forwards;font-family:"Segoe UI",Arial,sans-serif}
  @keyframes in{to{opacity:1;transform:none;filter:none}}
  @keyframes out{to{opacity:0}}
</style></head><body><div class="bg"></div><div class="grid"></div>
<div class="wrap"><h1>${spans}</h1>${sub ? `<div class="sub">${sub}</div>` : ""}</div></body></html>`;
}

(async () => {
  const { title, out, sub, secs } = args();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "card-"));
  const browser = await chromium.launch({ executablePath: CHROME });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.setContent(html(title, sub, secs), { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => document.getAnimations().forEach((a) => a.pause()));
  const frames = Math.round(secs * FPS);
  for (let f = 0; f < frames; f++) {
    const t = (f / FPS) * 1000;
    await page.evaluate((t) => document.getAnimations().forEach((a) => (a.currentTime = t)), t);
    await page.screenshot({ path: path.join(dir, `f${String(f).padStart(4, "0")}.png`) });
  }
  await browser.close();
  execFileSync(FFMPEG, ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", path.join(dir, "f%04d.png"),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-r", String(FPS), out]);
  fs.rmSync(dir, { recursive: true, force: true });
  console.log("wrote", out);
})().catch((e) => { console.error(e); process.exit(1); });
