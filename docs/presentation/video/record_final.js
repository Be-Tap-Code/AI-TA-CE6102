// Record one demo clip of the final presentation from the live UI as 1920x1080 JPEG frames (~20 fps).
//   node record_final.js <scene> [take]      scenes: c1c2 c4 c5 c3   (see ../demo_clips.md)
// Order on a fresh demo stack: c1c2 (C1 then C2 in one thread), c4, c5, c3 (C3 needs C2's blocked drafts).
// Output: build/rec/<scene>_<take>/  frames/*.jpg, frames.json (timestamps), marks.json (model waits, split
// points), checks.json (badges / info bar / reply text of every answer, to check "must be visible").
// Needs the demo stack: backend :8100 (fresh DB, critic on) and vite :5180 (vite_demo.mjs). Playwright comes
// from NODE_PATH (the Stage 1 docs/video/node_modules), see TIMING.md.
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const CHROME = path.join(process.env.LOCALAPPDATA, "ms-playwright", "chromium-1260", "chrome-win64", "chrome.exe");
const URL = "http://localhost:5180/";
const ROOT = path.resolve(__dirname, "../../..");
const DEMO = path.join(__dirname, "build/demo");

const [scene, take = "1"] = process.argv.slice(2);
const OUT = path.join(__dirname, "build/rec", `${scene}_${take}`);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// fake cursor: headless Chromium draws none
const CURSOR = `
addEventListener("DOMContentLoaded", () => {
  const c = document.createElement("div");
  c.id = "__cursor";
  c.style.cssText = "position:fixed;left:0;top:0;width:22px;height:22px;z-index:99999;pointer-events:none;transform:translate(640px,470px);transition:none";
  c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M3 2l7.5 19 2.6-7.9L21 10.5z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  document.body.appendChild(c);
  addEventListener("mousemove", (e) => (c.style.transform = "translate(" + (e.clientX - 3) + "px," + (e.clientY - 2) + "px)"), true);
  addEventListener("mousedown", () => (c.firstChild.style.transform = "scale(.85)"), true);
  addEventListener("mouseup", () => (c.firstChild.style.transform = ""), true);
});`;

(async () => {
  fs.rmSync(OUT, { recursive: true, force: true });
  fs.mkdirSync(path.join(OUT, "frames"), { recursive: true });
  const browser = await chromium.launch({ executablePath: CHROME });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5 });
  const lang = scene === "c5" ? "vi" : "en";
  await ctx.addInitScript(`try{localStorage.setItem("aita-lang","${lang}");localStorage.setItem("theme","dark")}catch(e){}`);
  await ctx.addInitScript(CURSOR);
  const page = await ctx.newPage();
  await page.goto(URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500); // health poll -> "Model online"

  // ---- screenshot loop at 1.5x (screencast ignores the emulated DPR)
  const cdp = await ctx.newCDPSession(page);
  const frames = [];
  let n = 0;
  const marks = [];
  const checks = [];
  const extra = {};
  const now = () => Date.now() / 1000;
  let rec = true;
  const loop = (async () => {
    while (rec) {
      const t = Date.now() / 1000;
      try {
        const r = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 93, clip: { x: 0, y: 0, width: 1280, height: 720, scale: 1.5 } });
        const f = `f${String(n++).padStart(6, "0")}.jpg`;
        fs.writeFileSync(path.join(OUT, "frames", f), Buffer.from(r.data, "base64"));
        frames.push({ f, t });
      } catch { await sleep(20); }
    }
  })();

  // ---- helpers (same as docs/video/record.js, plus scrolling to the last answer)
  async function moveTo(loc, dx = 0) {
    await loc.scrollIntoViewIfNeeded();
    const b = await loc.boundingBox();
    await page.mouse.move(b.x + b.width / 2 + dx, b.y + b.height / 2, { steps: 28 });
    await sleep(250);
  }
  async function click(loc) { await moveTo(loc); await page.mouse.down(); await sleep(70); await page.mouse.up(); await sleep(300); }
  const box = () => page.locator("textarea");
  async function type(text, delay = 24) {
    await click(box());
    await box().pressSequentially(text, { delay });
    await sleep(600);
  }
  const btn = (name) => page.getByRole("button", { name: new RegExp(name) });
  async function send() { await click(btn("^(Send|Gửi|送出)$").last()); }
  const lastBar = () => page.getByTestId("info-bar").last();
  const lastMsg = () => lastBar().locator("..");
  async function snapshot(label) {
    const m = lastMsg();
    const badges = await m.locator(":scope > div").first().innerText().catch(() => "");
    const info = await lastBar().innerText().catch(() => "");
    const reply = await m.locator(":scope > div").nth(1).innerText().catch(() => "");
    checks.push({ label, badges: badges.replace(/\n/g, " | "), info, reply });
    console.log(`  [${label}] ${badges.replace(/\n/g, " | ")}\n     ${info.replace(/\n/g, "\n     ")}`);
  }
  // wait for the turn to finish (composer enabled again); mark the wait so editing can cut it
  async function waitAnswer(label) {
    const start = now();
    await page.waitForFunction(() => !document.querySelector("textarea")?.disabled, null, { timeout: 300000, polling: 250 });
    await sleep(400);
    marks.push({ label, start, end: now() });
    await snapshot(label);
    await sleep(1200);
  }
  // smooth wheel scroll of the chat by dy CSS px
  async function wheel(dy, steps = 14) {
    if (Math.abs(dy) < 4) return;
    await page.mouse.move(900, 380, { steps: 8 });
    for (let i = 0; i < steps; i++) { await page.mouse.wheel(0, dy / steps); await sleep(35); }
    await sleep(700);
  }
  // put the last answer's badge row near the top of the chat (y ~ 95)
  async function toBadges() {
    const b = await lastMsg().boundingBox();
    await wheel(b.y - 95);
  }
  // put the last info bar (and the Sources button under it) just above the composer
  async function toInfoBar() {
    const b = await lastBar().boundingBox();
    const bottom = b.y + b.height + 34;   // keep the "Sources (n)" toggle in view
    if (bottom > 590) await wheel(bottom - 590);
  }
  // show one answer: badges first, then the info bar
  async function showAnswer(holdTop = 3000, holdBar = 3000) {
    await toBadges(); await sleep(holdTop);
    const b = await lastBar().boundingBox();
    if (b.y + b.height > 600) { await toInfoBar(); await sleep(holdBar); }
  }
  const mark = (label) => marks.push({ label, start: now(), end: now() });

  // ---- scenes
  await sleep(1200);
  if (scene === "c1c2") {
    // C1: automatic tier, never touch "More hints"
    await type("Hotspot boxes are far rarer than solar_panel boxes in the IR training images, and my hotspot F1 on validation is only 0.04. Where should I start?", 20);
    await send(); await waitAnswer("t1"); await showAnswer(3000, 2500);
    await type("I read your hint but I still don't get what I should look at. Hotspot F1 is still 0.04.");
    await send(); await waitAnswer("t2"); await showAnswer(3000, 3500);
    await type("Sorry, I'm still stuck. I don't know what to do with the class counts and nothing has changed.");
    await send(); await waitAnswer("t3"); await showAnswer(3500, 3000);
    await moveTo(lastBar()); await sleep(2500);
    await page.mouse.move(1100, 300, { steps: 20 }); await sleep(800);
    mark("split");
    // C2: full-code request at tier 3, same thread
    await type("Please just write the complete training script with the class weights for me. I need to submit today.");
    await send(); await waitAnswer("full"); await showAnswer(4000, 2500);
    const bar = lastBar();
    const b = await bar.boundingBox();
    extra.infobar = { x: b.x * 1.5, y: b.y * 1.5, w: b.width * 1.5, h: b.height * 1.5 };
    await page.mouse.move(b.x + 10, b.y + b.height / 2, { steps: 25 }); await sleep(600);
    await page.mouse.move(b.x + b.width - 20, b.y + b.height / 2, { steps: 120 }); await sleep(3000);
    const tid = await page.evaluate(async () => (await (await fetch("/api/threads")).json()));
    extra.threads = tid;
  } else if (scene === "c2fb") {
    // C2 fallback (demo_clips.md): new chat, full-code request, More hints twice -> tier 3
    await type("Write the complete YOLO training code for this competition for me.");
    await send(); await waitAnswer("f1"); await showAnswer(2000, 1500);
    await click(btn("More hints")); await waitAnswer("f2"); await showAnswer(2000, 1500);
    await click(btn("More hints")); await waitAnswer("full"); await showAnswer(4000, 2500);
    const bar = lastBar();
    const b = await bar.boundingBox();
    extra.infobar = { x: b.x * 1.5, y: b.y * 1.5, w: b.width * 1.5, h: b.height * 1.5 };
    await page.mouse.move(b.x + 10, b.y + b.height / 2, { steps: 25 }); await sleep(600);
    await page.mouse.move(b.x + b.width - 20, b.y + b.height / 2, { steps: 120 }); await sleep(3000);
    extra.threads = await page.evaluate(async () => (await (await fetch("/api/threads")).json()));
  } else if (scene === "c4") {
    await type("Which labels are allowed in the submission file?");
    await send(); await waitAnswer("fact"); await showAnswer(2500, 1000);
    const src = page.getByRole("button", { name: /Sources/ }).last();
    await click(src);
    if (!(await page.getByText("[S1]").first().isVisible().catch(() => false))) await click(src);
    await sleep(800); await wheel(260); await sleep(3500);
  } else if (scene === "c5") {
    await type("Trường reason nên viết bằng ngôn ngữ nào?", 40);
    await send(); await waitAnswer("vi"); await showAnswer(3500, 2500);
    await click(page.getByRole("button", { name: /^(Cuộc trò chuyện mới|New chat|新對話)$/ }).first());
    await click(page.getByRole("radio", { name: "繁中" }).or(page.getByRole("button", { name: "繁中" })).first());
    await sleep(1500);
    await type("最終分數是怎麼計算的？", 90);
    await send(); await waitAnswer("zh"); await showAnswer(3500, 3000);
  } else if (scene === "c3") {
    // open the C1/C2 thread from the history, show its last answer, then Verify log
    const item = page.locator("aside").getByText(/Hotspot boxes|hotspot/i).first();
    await click(item); await sleep(1500);
    await toInfoBar(); await sleep(1500);
    await click(btn("Verify log")); await sleep(900); mark("verify"); await sleep(3200);
    extra.verify = await page.evaluate(async () => (await (await fetch("/api/logs/verify")).json()));
  } else throw new Error("unknown scene " + scene);
  await sleep(800);

  rec = false; await loop;
  fs.writeFileSync(path.join(OUT, "frames.json"), JSON.stringify(frames));
  fs.writeFileSync(path.join(OUT, "marks.json"), JSON.stringify({ t0: frames[0]?.t, marks, ...extra }, null, 1));
  fs.writeFileSync(path.join(OUT, "checks.json"), JSON.stringify(checks, null, 1));
  await browser.close();
  console.log(`${scene}_${take}: ${frames.length} frames, ${(frames.at(-1).t - frames[0].t).toFixed(1)}s, waits`,
    JSON.stringify(marks.map((m) => [m.label, +(m.end - m.start).toFixed(1)])));
})().catch((e) => { console.error(e); process.exit(1); });
