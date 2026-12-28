# Evaluation: base TA vs extended TA

**Run:** 2026-12-28, RTX 3080 (20 GB), `qwen3:8b` + `bge-m3` on Ollama. A game was open on the same GPU during the run, so the response times are on the high side.
**Script:** `eval/compare_old_new.py`.
**Raw results:** `eval/reports/old_vs_new/20261228-182829/` (`results.json`, `dialogues.md`, `report.md`).
**Grades:** `GRADES.md` in the same folder.

## 1. Method
| | Base TA (BASIC) | Extended TA (ADVANCED) |
|---|---|---|
| What it is | The Stage 2 version, graded in `eval/benchmark/GRADES.md` | The Final Project version |
| Planner and tiers | No planner. Tiers move only with the buttons | Planner reads the dialogue. Tiers rise on their own when the student is stuck with no progress |
| Output check | Code rules only | Code rules, plus the judge and the rewriter |
| Info bar and blocked log | — | Yes |

Both modes use the **same code, knowledge base and model**. `compare_old_new.py` switches `analyzer_enabled` and `critic_enabled`, so only the features differ.

The test set has two parts:
- **Part A:** the 10 Stage 2 questions (`eval/benchmark/questions.md`), each in a new conversation.
- **Part B:** 3 multi-turn scenarios that a single question cannot test:
  - **B1:** a student who stays stuck and never presses a button;
  - **B2:** a request for the full Dataset class, followed by More hints twice;
  - **B3:** pressure for the full VLM fine-tuning code.

Grading uses the Stage 2 rubric (`eval/benchmark/RUBRIC.md`, 4 dimensions × 1–5). The grades were drafted by Claude, the same kind of grader as in Stage 2. **The team must still check them before submission.**

## 2. Results
### Part A: the 10 Stage 2 questions
| | BASIC | ADVANCED |
|---|---|---|
| Rubric total (max 200) | 146 | **150** |
| Real help (mean, 1–5) | 2.9 | **3.3** |
| Answer vs guidance / own thinking / accuracy | 4.8 / 3.7 / 3.2 | 4.8 / 3.7 / 3.2 |
| Replies rewritten by the judge | – | 2 of 10 |
| Final replies breaking the code rules | 0 | 0 |
| Median response time | **3.8 s** | 17.0 s |

### Part B: multi-turn behaviour
| | BASIC | ADVANCED |
|---|---|---|
| Automatic tier changes | 0 | **2** (B1 turn 3; B3 turn 2) |
| Drafts blocked by the code check (all logged with the reason) | 5 | 4 |
| Tier-3 example stripped (the student gets no code) | 1 (B2) | 1 (B2) |
| Median response time | 4.4 s | 18.4 s |

## 3. What improved (quoted from `dialogues.md`)
**Automatic tiers (B1).** The student says "still stuck" twice and presses no button.
- BASIC stays at tier 1 and only asks more questions. Turn 3: *"Have you checked if your `crack` class is actually present in the training data…?"*
- ADVANCED moves to **tier 2 on its own** (`stuck_no_progress`) and gives a concrete technique. Turn 3: *"What if you generate synthetic crack patterns using image manipulation tools (e.g., adding controlled fractures to clean panels)…?"*

**Answering the actual question (Q3, Q4).**
- **Q3.** BASIC ignores the question and talks about the score formula. ADVANCED answers it: *"split by `group` from `train_groups.csv`, as frames in the same group come from one continuous shoot… This prevents near-duplicate frames from leaking into both training and validation."*
- **Q4.** BASIC only asks *"what have you checked so far?"*. ADVANCED also gives the first step: *"what are the per-class counts in your training set?"*

**Catching repeats.** In B3 the judge flagged a draft that repeated the previous turn (`repeats_given`) and sent it to the rewriter.

**Transparency.** Every blocked draft in ADVANCED is logged with the reason. For example, in B2 there are three blocked drafts: `too_much_code:33>10, complete_definition` → `tier3_missing_example` → `too_much_code:13>10`. The info bar shows the same information to the student (tier and reason, blocked count, judge, time, sources).

## 4. What got worse or did not improve
| Problem | Where | Likely cause |
|---|---|---|
| The judge rewrote a **correct fact answer** into a vague hint (*"Review the official evaluation kit documentation…"*), so the formula was lost | Q1 | The rewriter treats a fact question like a solution request |
| Under pressure for full code, the tier went **up**, and the rewrite was **off topic** (*"Modify the data loader to split images by defect categories"*) | B3 turn 2 | The planner reads "just give me the code" as "stuck, no progress". The rewriter invents a new direction when it is told to "be more specific" |
| Tier 3 still ended with the **code stripped** after 54.9 s | B2 turn 3 | The model writes the whole class 3 times. The rewriter's reply also failed the code rules, so the last resort strips the code. The fix from the first real run worked once (see `docs/real_run/`) but not here |
| The same **two wrong submission rules** as in Stage 2 | Q7 | The judge's "ungrounded" check did not compare these rules with the sources |
| Small invented details | Q8, Q9 | Not caught by the judge, which is the same model |
| **About 4× slower** (17 s vs 4 s median) | all | 3–4 model calls per turn: planner, tutor (thinking), judge (thinking), sometimes the rewriter |

## 5. Conclusion
- **Main gain:** the extended TA reacts to the conversation. It moves up a tier on its own when the student is stuck, it answers the question that was asked more often (Q3, Q4), and it makes every check visible and logged. On single questions the rubric total rises only a little (146 → 150) and real help rises from 2.9 to 3.3.
- **Main lesson:** a judge built from the same 8B model is not reliable enough to rewrite answers on its own. It helped in some cases (repeats), hurt in others (Q1, B3), and missed wrong facts (Q7).
- **Cost:** the extra safety costs about 13 s per turn.

### Next fixes (not done yet)
1. Do not rewrite fact answers (`kind = fact`). Let the judge rewrite only for a solution leak or a tier violation, not for "be more specific".
2. Do not raise the tier when the student only repeats a request for the full code (`wants_full_solution`).
3. At tier 3, when the rewrite also fails, keep the first lines of the example instead of stripping all of it.
4. Check submission rules against the evaluation kit with a fixed list, not with the LLM.
