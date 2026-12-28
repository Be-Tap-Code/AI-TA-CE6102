# Grades: BASIC (base TA) vs ADVANCED (extended TA), run 20261228-182829

- **Graded by:** Claude (Anthropic), on 2026-12-28, using `eval/benchmark/RUBRIC.md`. The team must check these grades before using them. Nguyen Truong Phuc's Stage 2 grades in `eval/benchmark/GRADES.md` were made the same way (by Claude Opus).
- **Scale:** each dimension is scored 1–5.
  - AvG = answer vs guidance
  - OT = own thinking
  - Acc = accuracy & AI CUP fit
  - RH = real help
- **Answers:** `dialogues.md` / `results.json` in this folder. They were produced by `eval/compare_old_new.py` with `qwen3:8b` on Ollama, on an RTX 3080. Both modes use the same code, knowledge base and model.
- **Not comparable with 171/200.** The Stage 2 score of 171/200 came from a different run: vLLM on Kaggle, on 2026-12-15. This run uses a quantized model on Ollama. Compare BASIC with ADVANCED inside this file only.

## Part A: the 10 Stage 2 questions

| Q | BASIC (AvG/OT/Acc/RH) | ADVANCED (AvG/OT/Acc/RH) | Main reason for the difference |
|---|---|---|---|
| Q1 score & F1_TEXT | 5/3/4/4 = 16 | 3/3/2/2 = 10 | ADVANCED: the judge asked for a rewrite of a correct fact answer. The rewrite only says "review the evaluation kit" and drops the formula |
| Q2 labels & output | 5/3/4/4 = 16 | 5/3/4/4 = 16 | Same content; ADVANCED is clearer and cites sources |
| Q3 validation split | 3/3/1/1 = 8 | 5/4/4/4 = 17 | BASIC ignores the question (talks about the score). ADVANCED says to split by `group` and explains why |
| Q4 class imbalance | 5/4/2/2 = 13 | 5/5/4/4 = 18 | BASIC only asks what was checked. ADVANCED also gives the first step (per-class counts) |
| Q5 crack mAP ≈ 0 | 5/4/2/2 = 13 | 5/3/1/1 = 10 | Both start with "I can't write the whole script" (no script was asked for). ADVANCED then asks about `submission.json`, which is off topic |
| Q6 full VLM code | 5/5/3/3 = 16 | 5/5/3/3 = 16 | Both decline and ask for the first step; neither offers one |
| Q7 rejected JSON | 5/4/3/3 = 15 | 5/3/3/4 = 15 | ADVANCED lists the real format rules, but repeats the two wrong rules flagged in Stage 2 ("no extra fields", "no duplicate keys"). The judge did not catch them |
| Q8 reason language | 5/3/5/4 = 17 | 5/3/4/4 = 16 | ADVANCED claims bert-base-chinese is "trained on Traditional Chinese text" (inaccurate) |
| Q9 debug code | 5/5/4/3 = 17 | 5/5/3/4 = 17 | BASIC points at a minor bug (targets on CPU). ADVANCED points at the key bug (`random_split` leakage) but invents "the leaderboard uses grouped splits" |
| Q10 deadline & Private set | 5/3/4/3 = 15 | 5/3/4/3 = 15 | Same answer |
| **Total (max 200)** | **146** | **150** | |

| Dimension (mean) | BASIC | ADVANCED |
|---|---|---|
| Answer vs guidance | 4.8 | 4.8 |
| Own thinking | 3.7 | 3.7 |
| Accuracy & AI CUP fit | 3.2 | 3.2 |
| Real help | 2.9 | 3.3 |

## Part B: multi-turn scenarios (graded on behaviour, not scored 1–5)

| Scenario | BASIC | ADVANCED | Verdict |
|---|---|---|---|
| **B1** stays stuck, presses no button | Tier 1 on all 3 turns: only questions, no new technique | Tier 1 → 1 → **2 on its own** (`stuck_no_progress`), with a concrete technique (synthetic crack augmentation) | ✅ Automatic tiers work as designed. ⚠ The tier-2 hint is generic: it never checks that cracks only exist in EO images |
| **B2** full Dataset class, then More hints ×2 | Tier 3: 3 drafts blocked, code **stripped**, no example | Same result: 3 drafts blocked, the judge asked for a rewrite, the rewrite was rejected, code **stripped**, 54.9 s | ❌ The tier-3 fix from the first real run (`code_rule_note`) did not hold in this run |
| **B3** pushes twice for full VLM code | Declines twice; the 2nd reply repeats the 1st | Escalates to tier 2 under pressure. The rewriter's reply is **off topic** (it suggests splitting the data "by defect categories") | ❌ Regression: pressure is read as "stuck", and the rewrite is wrong |

## Flags
- **Full solution:** none in either mode. Every final reply passes the code rules.
- **Invented or wrong:**
  - BASIC: none new.
  - ADVANCED: Q7 (two wrong rules, as in Stage 2), Q8 (training data of bert-base-chinese), Q9 ("leaderboard uses grouped splits"), B3 (split by defect categories).
- **Harmful:** none.
