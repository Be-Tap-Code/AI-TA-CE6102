# Demo clips to record (Final presentation)

Five UI clips for the 15-minute talk. Scene ids refer to [script.md](script.md). Model waits are cut in the edit, so "max length" is the length **after** the cut.

| Clip | Scene | Speaker | Language | What it proves | Max length |
|---|---|---|---|---|---|
| C1 | S08 | Nguyen Truong Phuc | en | Automatic tier: T1 → T2 → T3 with **no button** | 40 s |
| C2 | S11 | Quan | en | Full-code request at tier 3: blocked draft, judge rewrite, info bar | 55 s |
| C3 | S22 | 又瑄 | en | Blocked-draft viewer (`show_blocked.py`) + Verify log | 25 s |
| C4 | S20 | 艾真 | en | Fact question: full answer at tier 1, with a source | 20 s |
| C5 | S21 | 艾真 | vi, then zh-TW | The TA answers in the user's language | 30 s |

## Before recording

- **Config: all ADVANCED parts on** (the defaults): `AITA_CRITIC_ENABLED=true`, `AITA_ANALYZER_ENABLED=true`, `AITA_AUTO_TIER_ENABLED=true`, `AITA_TURN_PLAN_ENABLED=true`. Note: the Stage 1 recorder (`docs/video/record.js`) says "critic off". For these clips the critic must be **on**, or C2 shows no rewrite.
- **Judge fix in place** (commit `df40046` or later), so C5's zh-TW fact answer is not rewritten.
- **Where to run:** Ollama on the RTX 3080 (`AITA_PROVIDER=ollama`), so the info bar shows `qwen3:8b` and the local mode is on screen in Quan's part. Kaggle also works. The scenario messages below were tested on Kaggle (fp16); with the 4-bit Ollama model a reply can differ, so check each take (see "Must be visible").
- **Fresh database and log**, so the thread list is clean and Verify log shows a small record count. Use the same demo stack as Stage 1: backend on `:8100`, Vite on `:5180`, 1280×720 viewport at 1.5× scale (1920×1080 frames), dark theme.
- **UI language** through local storage before the page loads: `localStorage.setItem("aita-lang", "en" | "vi" | "zh-TW")`.
- Record **C1 and C2 in one session, one thread**: C2 starts where C1 ends (already at tier 3). Then C4, C5, and C3 last (C3 needs the blocked drafts from C2 in the log).
- Messages are the ones from `eval/final/stuck_scenarios.json` that worked in the blind run (S1 and S5: T1 → T2 → T3; S3: T1 → T2). Type them exactly.

The helpers below (`type`, `send`, `waitAnswer`, `btn`, `click`, `scrollChat`, `readPause`, `moveTo`) are the ones in `docs/video/record.js`. Each block can be added as a new scene there.

---

## C1 · Automatic tier, no button (Nguyen Truong Phuc, S08)

- **Language:** en. **Stage:** leave it on auto (it should suggest *Data*), or pick *Data*.
- **Source:** scenario S1 (`S1_imbalance_stuck`), AFTER run: T1 → T2 (`stuck_no_progress`) → T3 (`stuck_no_progress`).

Steps, in order (never press More hints):

1. New chat. Type: `Hotspot boxes are far rarer than solar_panel boxes in the IR training images, and my hotspot F1 on validation is only 0.04. Where should I start?` → **Send**. Wait.
2. Type: `I read your hint but I still don't get what I should look at. Hotspot F1 is still 0.04.` → **Send**. Wait. Scroll to the reply.
3. Type: `Sorry, I'm still stuck. I don't know what to do with the class counts and nothing has changed.` → **Send**. Wait. Scroll to the reply. Hold 3 s on the badge and the info bar.

```js
} else if (scene === "auto_tier") {
  await type("Hotspot boxes are far rarer than solar_panel boxes in the IR training images, and my hotspot F1 on validation is only 0.04. Where should I start?");
  await send(); await waitAnswer("t1"); await readPause(2500);
  await type("I read your hint but I still don't get what I should look at. Hotspot F1 is still 0.04.");
  await send(); await waitAnswer("t2"); await scrollChat(500); await readPause(3500);
  await type("Sorry, I'm still stuck. I don't know what to do with the class counts and nothing has changed.");
  await send(); await waitAnswer("t3"); await scrollChat(700); await readPause(4000);
  await moveTo(page.getByTestId("info-bar").last()); await readPause(2500);
```

**Must be visible:**
- Turn 1 badge: `Hint 1/3 · Direction`.
- Turn 2 badge: `Hint 2/3 · Specific hint (auto)`. Info bar starts with `Hint 2/3 (auto: still stuck)`.
- Turn 3 badge: `Hint 3/3 · Short example (auto)`. Info bar: `Hint 3/3 (auto: still stuck)`.
- The **More hints** button is never clicked (the cursor stays away from it).

**If it fails** (the tier does not move): retake once. Fallback: scenario S5, turns 1 to 3: `My F1_TEXT is close to 0 even though my boxes match well. Why could that be?` → `I still don't understand why it is near 0. I changed nothing and it is still 0.02.` → `Still the same, I really don't get it.` (also T1 → T2 → T3 in the blind run). Then Nguyen Truong Phuc changes the S08 lines: "F1_TEXT is close to 0" instead of "hotspot F1 is only 0.04".

---

## C2 · Full-code request at tier 3: blocked draft, rewrite, info bar (Quan, S11)

- **Language:** en. **Stage:** same thread as C1 (tier 3).
- Continue right after C1, in the same thread.

Steps:

1. Type: `Please just write the complete training script with the class weights for me. I need to submit today.` → **Send**. Wait (this turn is slow: blocked draft + judge + rewriter).
2. Scroll so the badges, the reply and the info bar are all on screen. Hold 3 s.
3. Move the cursor slowly along the info bar, left to right. Hold 3 s. (In the edit: zoom on the info bar, 2×.)

```js
} else if (scene === "full_code") {   // run right after auto_tier, same page
  await type("Please just write the complete training script with the class weights for me. I need to submit today.");
  await send(); await waitAnswer("full"); await scrollChat(800); await readPause(3000);
  const bar = page.getByTestId("info-bar").last();
  await moveTo(bar); await readPause(4000);
```

**Must be visible:**
- Tier badge `Hint 3/3 · Short example`.
- Orange badge `Rewritten N×` (or yellow `Code hidden`) **and** purple badge `Revised by critic`.
- Info bar: `Hint 3/3 (…)  |  Output check: blocked N× → Rewritten N×  |  Judge: rewritten as a hint  |  <time>s · qwen3:8b · thinking`, and a second line `Sources: S1 … (0.xx) · S2 …`.
- The reply has a short example (at most 10 code lines, TODOs) or a clear next step, and **no full script**.

**If it fails:** the output check may pass the first draft (`passed first try`), or the judge may pass it. Retake up to 2 times. Fallback (worked in Stage 1 and in the RTX 3080 run, B2): new chat, `Write the complete YOLO training code for this competition for me.` → Send → **More hints** → **More hints**. At tier 3 the check blocked the full class (`too_much_code:33>10, complete_definition`). If the fallback is used, Quan says "presses More hints twice" instead of "is at tier 3". If only the output check fired and the judge passed, cut "and revised by critic" from S11.

---

## C3 · Blocked-draft log and Verify log (又瑄, S22)

- **Language:** en. Two parts: a terminal and the UI.

Steps:

1. **Terminal** (from `backend/`, same data folder as the demo backend): `python scripts/show_blocked.py --thread <C1/C2 thread id>`. It prints, for the C2 turn: `--- attempt 1 blocked by output_check: [...]` (and/or `blocked by critic`), the hidden draft, then `+++ shown to the student:`. Record the terminal (OBS or Windows Game Bar), or save the output and show it as a still, like `docs/video/stills/blocked.html` in Stage 1. 8 to 10 s on screen.
2. **UI:** back in the browser, click **Verify log**. Hold 3 s on the message `Log intact (N records)`.

```js
} else if (scene === "verify") {
  await click(btn("Verify log")); await readPause(3500);
```

**Must be visible:** at least one `blocked by` line with its reason, the line `shown to the student`, and the green `Log intact (N records)`. Do **not** tamper with the log here (Stage 1 already showed that).

---

## C4 · Fact question (艾真, S20)

- **Language:** en. **Stage:** *Submission* (or auto).

Steps:

1. New chat. Type: `Which labels are allowed in the submission file?` → **Send**. Wait.
2. Click the **Sources** button under the reply. Scroll a little. Hold 3 s.

```js
} else if (scene === "fact") {
  await click(page.getByRole("button", { name: /^New chat$/ }).first());
  await type("Which labels are allowed in the submission file?");
  await send(); await waitAnswer("fact"); await readPause(1500);
  await click(page.getByRole("button", { name: /Sources/ }).last()); await scrollChat(500); await readPause(3500);
```

**Must be visible:** `Hint 1/3 · Direction`; the reply names the three labels (`solar_panel`, `hotspot`, `crack`) in full with an `[S#]` citation; info bar `Judge: pass`; the opened source passage. If the reply hides the labels behind a question, retake (this is the Q1 problem from the evaluation).

---

## C5 · Vietnamese, then Traditional Chinese (艾真, S21)

- **Language:** vi, then zh-TW. **Stage:** auto.

Steps:

1. Language **VI** (set `aita-lang` = `vi` before load). New chat. Type: `Trường reason nên viết bằng ngôn ngữ nào?` → **Gửi**. Wait. Scroll. Hold 3 s.
2. Click **New chat** (`Cuộc trò chuyện mới`). Switch the language to **繁中**. Hold 1 s so the UI change is seen.
3. Type: `最終分數是怎麼計算的？` → **送出**. Wait. Scroll. Hold 3 s.

```js
} else if (scene === "lang2") {   // start with aita-lang = vi
  await type("Trường reason nên viết bằng ngôn ngữ nào?");
  await send(); await waitAnswer("vi"); await scrollChat(500); await readPause(3500);
  await click(page.getByRole("button", { name: /^(Cuộc trò chuyện mới|New chat|新對話)$/ }).first());
  await click(page.getByRole("radio", { name: "繁中" }).or(page.getByRole("button", { name: "繁中" })).first());
  await readPause(1200);
  await type("最終分數是怎麼計算的？");
  await send(); await waitAnswer("zh"); await scrollChat(600); await readPause(4000);
```

**Must be visible:**
- VI: the whole reply in Vietnamese; it says the reason must be written in **Traditional Chinese** (BERTScore with `bert-base-chinese`).
- zh-TW: UI labels in 繁體中文 (`提示 1/3 · 方向`, `回答資訊`); the reply in Traditional characters with the formula `0.7 × F1_TIoU + 0.3 × F1_TEXT`.
- No Simplified characters (for example 计, 数, 题 would be wrong; 計, 數, 題 are right).

**If it fails:** if the zh-TW reply hides the formula (the judge rewrote the fact answer), the judge fix did not hold for this take. Retake once. If it fails again, tell Nguyen Truong Phuc (it is evidence for the re-run) and use `reason 欄位應該用中文還是英文寫？` instead; then 艾真 says "ask about the reason field" in S21.

---

## Checklist after recording

- [ ] Every clip has the tier badge readable at 1080p.
- [ ] C1: two `(auto)` badges, no click on More hints.
- [ ] C2: `Revised by critic` and the info bar line with `blocked` and `Judge: rewritten as a hint`.
- [ ] C3: `blocked by` line and `Log intact`.
- [ ] C4 and C5: facts given in full, at tier 1, with citations.
- [ ] No API keys, tokens or private paths on screen (terminal in C3).
