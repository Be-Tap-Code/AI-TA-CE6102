# Final presentation video: timing

Silent video (no audio track) for the team to add their own voices. Total **15:00.0** (900.0 s), 26 scenes, 204 subtitle cues.

- `build/final_presentation_silent.mp4`: no subtitles. Put the voice tracks on this one.
- `build/final_presentation_subtitled.mp4`: the same video with the script burned in as subtitles (`[Speaker] line`).
- [`final_presentation.srt`](final_presentation.srt): the subtitles; each cue is one spoken line from [`../script.md`](../script.md), timed inside its scene. Use it as a teleprompter: start speaking when your first cue appears.

Each scene starts at **Start**. Speak during the scene's script duration; the last 1 s of every scene is a silent pause before the next slide. In demo clips, the subtitles are timed to what happens on screen (badges, answers), so follow them there. `build/` is not in git (rebuild it, see below).

| # | Scene | Speaker | Start | End | Speech | On screen |
|---|---|---|---|---|---|---|
| 1 | S01 | 艾真 (Ai-Zhen) | 0:00.0 | 0:16.0 | 15 s | Slide 01 Title (01_title.png) |
| 2 | S02 | 艾真 (Ai-Zhen) | 0:16.0 | 0:57.0 | 40 s | Slide 02 Team and roles (02_team.png) |
| 3 | S03 | 艾真 (Ai-Zhen) | 0:57.0 | 1:33.0 | 35 s | Slide 03 Goal (03_goal.png) |
| 4 | S04 | 艾真 (Ai-Zhen) | 1:33.0 | 2:09.0 | 35 s | Slide 04 Base choice (04_base.png) |
| 5 | S05 | Nguyen Truong Phuc | 2:09.0 | 2:40.0 | 30 s | Slide 05 Architecture (05_architecture.png) |
| 6 | S06 | Nguyen Truong Phuc | 2:40.0 | 2:56.0 | 15 s | Slide 06 BASIC vs ADVANCED (06_basic_advanced.png) |
| 7 | S07 | Nguyen Truong Phuc | 2:56.0 | 3:22.0 | 25 s | Slide 07 Planner and automatic tiers (07_planner.png) |
| 8 | S08 | Nguyen Truong Phuc | 3:22.0 | 4:07.0 | 40 s | Demo clip C1 (automatic tier, no button) |
| 9 | S09 | Nguyen Truong Phuc | 4:07.0 | 4:43.0 | 35 s | Slide 08 Judge, rewriter and code checks (08_judge.png) |
| 10 | S10 | Quan | 4:43.0 | 5:34.0 | 50 s | Slide 09 Local mode and extras (09_extras.png) |
| 11 | S11 | Quan | 5:34.0 | 6:30.0 | 55 s | Demo clip C2 (full-code request at tier 3: judge rewrite, info bar) |
| 12 | S12 | Quan | 6:30.0 | 7:16.0 | 45 s | Slide 10 Evaluation method and the RTX 3080 run (10_eval_method.png) |
| 13 | S13 | Quan | 7:16.0 | 7:47.0 | 30 s | Slide 11 Kaggle blind run: totals (11_kaggle_totals.png) |
| 14 | S14 | Quan | 7:47.0 | 8:18.0 | 30 s | Slide 12 Latency (12_latency.png) |
| 15 | S15 | Nguyen Truong Phuc | 8:18.0 | 8:34.0 | 15 s | Slide 13 Automatic tier results (13_autotier.png) |
| 16 | S16 | Nguyen Truong Phuc | 8:34.0 | 9:00.0 | 25 s | Slide 14 Judge audit (14_judge_audit.png) |
| 17 | S17 | Nguyen Truong Phuc | 9:00.0 | 9:26.0 | 25 s | Slide 15 The Q1 case (15_q1_case.png) |
| 18 | S18 | Nguyen Truong Phuc | 9:26.0 | 9:57.0 | 30 s | Slide 16 The fix (16_fix.png) |
| 19 | S19 | 艾真 (Ai-Zhen) | 9:57.0 | 10:38.0 | 40 s | Slide 17 Testing on three setups and three languages (17_testing.png) |
| 20 | S20 | 艾真 (Ai-Zhen) | 10:38.0 | 10:59.0 | 20 s | Demo clip C4 (fact question, English) |
| 21 | S21 | 艾真 (Ai-Zhen) | 10:59.0 | 11:30.0 | 30 s | Demo clip C5 (Vietnamese, then Traditional Chinese) |
| 22 | S22 | 又瑄 (You-Xuan) | 11:30.0 | 11:56.0 | 25 s | Demo clip C3 (blocked-draft viewer and Verify log) |
| 23 | S23 | 又瑄 (You-Xuan) | 11:56.0 | 12:52.0 | 55 s | Slide 18 Docs and UI (18_docs_ui.png) |
| 24 | S24 | 又瑄 (You-Xuan) | 12:52.0 | 13:43.0 | 50 s | Slide 19 Weaknesses (19_weaknesses.png) |
| 25 | S25 | 又瑄 (You-Xuan) | 13:43.0 | 14:39.0 | 55 s | Slide 20 Lessons and future work (20_lessons_future.png) |
| 26 | S26 | 又瑄 (You-Xuan) | 14:39.0 | 15:00.0 | 20 s | Slide 21 Thank you (21_thanks.png) |

Speech per speaker: Ai-Zhen 3:35, Nguyen Truong Phuc 4:00, Quan 3:30, You-Xuan 3:25.

## Notes for the speakers (what the recorded clips show)

- **S08 (C1)**: as planned. Turn 1 `Hint 1/3 · Direction`, turn 2 `Hint 2/3 · Specific hint (auto)` with info bar `Hint 2/3 (auto: still stuck)`, turn 3 `Hint 3/3 · Short example (auto)`. More hints is never clicked. The clip runs about 4 s longer than 40 s.
- **S11 (C2)**: the badges are `Hint 3/3 · Short example`, orange `Rewritten 1×` and purple `Revised by critic`; the reply has a 2-line example and a question, no full script. But the **output check passed the draft** (info bar: `Output check: passed first try | Judge: rewritten as a hint`); the judge (critic) blocked it for technical errors. Three takes (two in the thread, one with the More-hints fallback) all gave this. Quan: replace "The model wrote too much code, so the output check blocked the draft. Then the judge asked for a rewrite." with "The code rules passed the draft, but the judge found errors in it and asked for a rewrite." and say "It shows that the code check passed, and the judge verdict" instead of "how many drafts were blocked". The last 15 s of S11 is a zoom on the info bar.
- **S20 (C4)**: `Hint 1/3 · Direction`, all three labels in full with `[S4]`, `Judge: pass`, the S4 passage open.
- **S21 (C5)**: the Vietnamese reply says the reason must be Traditional Chinese (BERTScore); the zh-TW reply gives `score = 0.7 × F1_TIoU + 0.3 × F1_TEXT`, Traditional characters only, `Judge: pass`.
- **S22 (C3)**: terminal still of `show_blocked.py --thread 2` (the C1/C2 thread: 2 drafts blocked by the critic, the turn-2 and the C2 draft; the still shows the C2 one), then Verify log: `Log intact (28 records)`.

Clips used: c1c2 take 2, c4 take 1, c5 take 1, c3 take 2 (`build/rec/<clip>_<take>/`). The waits for the model are cut to 1.8 s with a "Model wait cut (N s)" tag; the rest of each demo scene is the answer held on screen.

## Rebuild (one command)

After re-rendering a slide PNG (for example the `[PENDING RE-RUN]` values on slides 11 and 16) or editing `script.md`, run from the repo root in Git Bash:

```sh
NODE_PATH="<Stage 1 repo>/docs/video/node_modules" "$HOME/anaconda3/envs/mandarin-speech2text/python.exe" docs/presentation/video/edit_final.py
```

It re-encodes every slide from `slides/png/`, re-cuts the clips from the recorded frames, rewrites the SRT, this file and both MP4s (about 5 min). No model server is needed. `NODE_PATH` (Playwright) is only needed if `build/stills/blocked.png` is missing. Change scene lengths in `script.md` (`### S13 · Quan · 30 s`); the subtitle text is the `>` quote of each scene. If [PENDING RE-RUN] text in S18 changes, the subtitles follow.

## Re-record a clip

Needs the Kaggle servers (or Ollama) and the demo stack:

1. Demo DB: copy `backend/data/aita.db` to `build/demo/aita_demo.db` and delete all rows of `chat_messages` and `chat_threads`.
2. Backend (from `backend/`): `AITA_DATABASE_PATH=<abs>/build/demo/aita_demo.db AITA_LOG_DIR=<abs>/build/demo/logs AITA_CRITIC_ENABLED=true python -m uvicorn app.main:app --port 8100`
3. Frontend: `npm ci` in `frontend/`, then `node docs/presentation/video/vite_demo.mjs` (port 5180, `/api` proxied to 8100).
4. From `docs/presentation/video/`: `NODE_PATH=... node record_final.js c1c2 <take>`, then `c4`, `c5`, `c3` (C3 last: it opens the C1/C2 thread and verifies the log). Each answer's badges and info bar are printed and saved in `checks.json`.
5. Delete `build/stills/` if the C2 thread changed, then rebuild with `python edit_final.py c1c2=<take> ...`.
