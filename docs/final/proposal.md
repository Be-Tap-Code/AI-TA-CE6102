# Final Project Proposal: Extended AI TA (CE6102)

*Draft, 2026-12-28. The team fills in each [TODO].*

## 1. Base and why

Base: **Happy's (Truong Phuc) AI TA** ([ntphuc149/CE6102_AITA](https://github.com/ntphuc149/CE6102_AITA)), with its git history.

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
| The judge (same model) passed a wrong F1_TIoU recall formula: `IoU × (1 − o)`, not `IoU × coverage` (same file). Measured: it catches about half of the real problems, precision 0.81, recall 0.52 (`docs/final/evaluation.md`) | Planned: a judge from another model family (DeepSeek-R1-Distill-Llama-8B) |
| Tier 1 sometimes names the fix ("GroupKFold"); the judge passes it (`docs/final_project_changes.md` §4). Measured: the judge passed 5 such tier-1 drafts (`docs/final/evaluation.md`) | The judge gets precise T1/T2/T3 rules (being implemented; re-run pending) |
| The judge blocks facts at tier 1 and thinks tier 3 requires code. Its rewrites made 7 of 16 replies worse. Q1 fell from 17 to 7 (`docs/final/evaluation.md`) | Fact turns are exempt from the tier rules. The rewriter keeps the facts and adds no new citations (being implemented; re-run pending) |
| Fact answers give the full formula at tier 1: long (same section) | Kept by design: facts are not solutions |
| Tier 1 gives little real help: 3.6/5 (`GRADES.md`) | The tier goes up on its own when the student stays stuck |

## 3. Extras

- **Ollama local mode:** `qwen3:8b` + `bge-m3`, no Kaggle needed.
- **Info bar** under each answer: tier and why, checks, judge verdict, time, sources.
- **Blocked-draft log:** every hidden draft and why (`backend/scripts/show_blocked.py`).
- **English by default**; VI and zh-TW stay.
- **Before/after evaluation** (`eval/final/`, results in `docs/final/evaluation.md`): old vs new TA on the same inputs, extras off and on.

## 4. Roles

| Member | Done so far (from git history and PROGRESS.md) | Final Project role |
|---|---|---|
| Happy (Truong-Phuc Nguyen) | Base AI TA: UI, backend, RAG, planner, auto tiers, critic/rewriter, checks, log, tests, Stage 1 benchmark | [TODO: team fills in] |
| Quan (Tran Minh Quan) | Ollama mode, info bar, blocked-draft log, real-run fixes, English default, PROGRESS.md | [TODO: team fills in] |
| 又萱 | Idea: info bar and blocked-draft log (from her AI TA) | [TODO: team fills in] |
| 艾真 | Idea: plan the hints each turn | [TODO: team fills in] |

- Evaluation runs: [TODO: team fills in]
- Presentation parts (each member presents their own part): [TODO: team fills in]
