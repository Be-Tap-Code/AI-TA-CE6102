# Final Project Proposal: Extended AI TA (CE6102)

**Team:** Nguyen Truong Phuc · Tran Minh Quan · 吳艾真 · 鄭又瑄 · 2026-12-28

## 1. Base and why

Base: **Nguyen Truong Phuc's AI TA** ([ntphuc149/CE6102_AITA](https://github.com/ntphuc149/CE6102_AITA)), with its git history.

Why this base:
- Best Stage 1 benchmark in the team: **171/200**, vs GPT-6 141 and Sonnet 5.5 135, same 10 questions. No full solutions (`eval/benchmark/GRADES.md`).
- ADVANCED parts already coded: planner, automatic tiers, critic/rewriter (`docs/advanced_design.md`).
- 146 tests and a hash-chained log.

## 2. Stage 2 weaknesses and fixes

| Weakness (evidence) | Fix |
|---|---|
| Needs 3 Kaggle accounts (tutor, embed, judge) and their GPU quota (`docs/advanced_design.md`) | Local mode on one PC with Ollama (`AITA_PROVIDER=ollama`) |
| First question took 116 s (`docs/real_run/smoke_before_fixes.md`) | Models load at start-up: 25.8 s |
| Tier 3: full `Dataset` class written 3 times, then all code stripped; no example left (same file) | The rewriter gets the exact code rule: a one-step example with TODOs (`smoke_after_fixes.md`) |
| "I will not write the whole script" repeated at every tier (same file) | The decline is said once |
| The judge (same model) passed a wrong F1_TIoU recall formula (same file). Measured: precision 0.81, recall 0.52 (`docs/final/evaluation.md`) | Planned: a judge from another model family |
| Tier 1 sometimes names the fix ("GroupKFold"); the judge passes it (`docs/final_project_changes.md` §4). Measured: the judge passed 5 such tier-1 drafts (`docs/final/evaluation.md`) | The judge gets precise T1/T2/T3 rules (done) |
| The judge blocks facts at tier 1 and thinks tier 3 requires code. Its rewrites made 7 of 16 replies worse. Q1 fell from 17 to 7 (`docs/final/evaluation.md`) | Fact turns are exempt from the tier rules. The rewriter keeps the facts and adds no new citations (done, 179 tests). Re-run: benchmark 155 to 164, Q1 back to 17 |
| Tier 1 gives little real help: 3.6/5 (`GRADES.md`) | The tier goes up on its own when the student stays stuck |

## 3. Features and their value

- **Automatic tiers + turn plan:** a stuck student gets more help without asking, and each hint builds on their idea. Decision accuracy 0.45 to 0.95.
- **Judge + rewriter:** catches full solutions that line counting cannot see. A blocked reply becomes a hint, not a refusal.
- **Ollama local mode:** `qwen3:8b` + `bge-m3` on one PC, so anyone can run the demo and the evaluation.
- **Info bar + blocked-draft log:** the student and the teacher can see every decision (tier, checks, judge, sources).
- **Before/after evaluation:** `eval/final/`, results in `docs/final/evaluation.md`.

## 4. Roles

| Member | Role |
|---|---|
| Nguyen Truong Phuc | Base AI TA: architecture, planner, judge/rewriter, React UI. Kaggle evaluation, judge fix, this proposal |
| Tran Minh Quan | Ollama local mode, info bar, blocked-draft log, real-GPU testing and fixes, RTX 3080 evaluation |
| 鄭又瑄 | README + system notes, UI polish, video editing. Idea: info bar and blocked-draft log |
| 吳艾真 | Team lead, eeClass submission, fact and language demos. Idea: plan the hints each turn |
| Everyone | Presents their own part in the English demo video |
