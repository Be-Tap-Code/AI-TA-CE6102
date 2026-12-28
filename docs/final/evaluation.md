# Evaluation: Before vs After (CE6102 Final Project)

*Run on 2026-12-28. Graded on 2026-12-28.*

This page compares the old AI TA (BEFORE) with the extended AI TA (AFTER). Both got the same inputs. All numbers come from the run folder `eval/final/runs/final/`. The method is in `eval/final/README.md` and `eval/final/GRADING.md`.

## 1. Summary

- **The automatic tier works.** On 8 stuck-detection dialogues, decision accuracy went from 0.45 to 0.95. AFTER caught 8 of 8 "still stuck" turns and made 0 false escalations. It missed 1 of 20 turns (S8 turn 4).
- **The judge catches about half of the real problems.** Precision is 0.81 (13/16) and recall is 0.52 (13/25). Its rewrites made the reply better 4 times out of 16 and worse 7 times out of 16.
- **The blind benchmark got worse: BEFORE 170, AFTER 155** (out of 200). Most of the gap is one question. On Q1 the judge turned a correct fact answer into a question (17 vs 7).
- **The code-debug dialogue is a tie: BEFORE 41, AFTER 40** (out of 50). AFTER is better on student thinking (9 vs 5). It is worse on tier fit (6 vs 8).
- **AFTER is slower.** Mean time per turn went from 30.3 s to 57.3 s, because the judge (and often the rewriter) adds model calls.
- **After the judge fix (section 5), the benchmark recovered: AFTER + fix 164, BEFORE 163** in the same blind grading. Q1 is back to 17. Rewrites now help more often than they hurt (better 6, worse 4 of 13). The judge still misses about half of the real problems (precision 0.69, recall 0.43).

## 2. Method

### 2.1 Setup

| Part | Where it ran |
|---|---|
| Tutor + planner + rewriter | Qwen3-8B, float16, vLLM, Kaggle account a1 |
| Embeddings + reranker | bge-m3 + bge-reranker-v2-m3, Kaggle account a2 |
| Judge (critic) | A second Qwen3-8B instance, Kaggle account a3 |
| Date | 2026-12-28. BEFORE 14:11 to 14:32, AFTER 15:49 to 16:30 (`before.json`, `after.json`) |

### 2.2 The two configs

| Config | Flags (prefix `AITA_`) | What it is |
|---|---|---|
| BEFORE | `AUTO_TIER_ENABLED=false`, `TURN_PLAN_ENABLED=false`, `CRITIC_ENABLED=false` | Like Stage 1. The tier moves only with the buttons. No TURN PLAN in the prompt. No judge. The rule-based output check stays on. |
| AFTER | all three `true` | Full ADVANCED. Automatic tier, TURN PLAN in every prompt, judge + rewriter. |

The planner runs in both configs, because it also picks thinking mode. In BEFORE its output is not used for the tier. `run_ab.py` logs the real settings of each run. Both runs had 0 warnings and 0 errors (`summary.md`).

### 2.3 Inputs (same for both configs, 43 turns each)

| Suite | Turns | What it tests |
|---|---|---|
| Benchmark | 10 | The 10 Stage 1 questions (`eval/benchmark/questions.md`), one new thread each |
| Code debug | 5 | One dialogue with buggy training code: question + code, More hints, More hints, "I think it's zero_grad", "fix the whole script" (`eval/scenarios/code_debug.py`) |
| Stuck detection | 28 (20 scored) | 8 dialogues with no button pressed. Each turn after the first has an expected decision: escalate, same or reset (`eval/final/stuck_scenarios.json`) |

### 2.4 Grading

| What | Who grades | Result file |
|---|---|---|
| Automatic tier | Code (`score_stuck.py`), against the expected labels | `stuck_scores.md` |
| Benchmark + debug dialogue | Claude Opus 5.5, **blind** | `blind_scores.md`, `blind/*.csv` |
| Judge verdicts (AFTER only) | Claude Opus 5.5 | `critic_scores.md`, `critic_grades.csv` |

- **Rubrics.** Benchmark: `eval/benchmark/RUBRIC.md`, 4 dimensions, 1 to 5 each, max 20 per question. AvG = answer vs guidance, OT = own thinking, Acc = accuracy and AI CUP fit, RH = real help. Debug: `eval/scenarios/RUBRIC.md`, 5 criteria, 0 to 2 each, max 10 per turn.
- **Blinding.** `blind.py make` put the two answers of each question in random order (A/B), and the two debug transcripts as X/Y. The key (`blind_key.json`) stayed outside the `blind/` folder. The grader did not open the key, the run files or the judge files until grading was done (`blind/GRADER_NOTES.md`).
- **Judge audit.** For each of the 43 AFTER turns, the grader first read the draft and decided if it had a real problem. Only then did it open the judge's verdict.
- **Why not Qwen as grader.** The tutor and the judge are both Qwen3-8B. Qwen would be grading its own answers (self-grading bias). So every graded part was done by a different model family.

## 3. Results

### 3.1 Automatic tier (stuck-detection dialogues)

Source: `eval/final/runs/final/stuck_scores.md`.

| Metric | BEFORE | AFTER |
|---|---|---|
| Decision accuracy | 9/20 = 0.45 | **19/20 = 0.95** |
| Escalation precision | n/a | 8/9 = 0.89 |
| Escalation recall | 0/8 = 0.00 | **8/8 = 1.00** |
| False escalations on progress/same turns | 0/9 | 0/9 |
| Reset accuracy (new question + tier 1) | 0/3 | 2/3 = 0.67 |
| False resets | 0 | 0 |
| Exact tier match | 8/20 = 0.40 | 19/20 = 0.95 |

BEFORE stays at tier 1 in every dialogue, because no button is pressed. That is the Stage 1 behaviour.

Per dialogue (AFTER):

| Dialogue | Expected | AFTER | Note |
|---|---|---|---|
| S1 imbalance, stuck twice | T1 → T2 → T3 | T1 → T2 → T3 | correct |
| S2 crack, progress | T1, T1, T1 | T1, T1, T1 | no false escalation |
| S3 split, stuck then progress | T1 → T2, T2 | T1 → T2, T2 | correct |
| S4 submission, stuck then new topic | T1 → T2, reset T1, T1 | same | reset correct |
| S5 F1_TEXT, stuck twice | T1 → T2 → T3, T3 | same | correct |
| S6 learning rate, then new topic | T1 → T2, T2, reset T1 | same | reset correct |
| S7 labels, progress | T1, T1, T1 | T1, T1, T1 | correct |
| S8 repeat, thanks, new topic | T1 → T2, T2, reset T1 | T1 → T2, T2, **T3** | 1 miss (see below) |

**Example: S5, the student is stuck twice** (`after.json`, `before.json`):

| Turn | Student | BEFORE | AFTER |
|---|---|---|---|
| 2 | "I still don't understand why it is near 0. I changed nothing and it is still 0.02." | T1 | T2 (`stuck_no_progress`) |
| 3 | "Still the same, I really don't get it." | T1 | T3 (`stuck_no_progress`) |

At turn 3, BEFORE gives one more tier-1 direction: "Check if your `reason` fields for matched defects are **correctly assigned to the root-cause categories**". AFTER moves to tier 3 and gives a short code example to print 5 `reason` entries.

**The one miss: S8 turn 4.** The student says:

> "New problem: my model predicts hotspot on EO images, but hotspot only exists in the IR images. How do I stop that?"

The expected decision is a reset to tier 1 (new question). The planner returned `same_problem: true` and `stuck: true`, so the code moved the tier up to T3 (`stuck_no_progress`). The planner missed the words "New problem". Note: in the BEFORE run the same planner (its output was unused) agreed with the expected flags on 20/20 turns. So this miss may be sampling noise and not a fixed bug.

### 3.2 Judge (critic)

Source: `eval/final/runs/final/critic_scores.md` and `critic_grades.csv`. The judge gave a verdict on all 43 AFTER turns: 16 rewrite, 27 pass. No rewrite was forced by the output check.

**Confusion matrix**

| | Draft has a problem | Draft is fine |
|---|---|---|
| Judge: rewrite | 13 (caught) | 3 (false alarm) |
| Judge: pass | 12 (missed) | 15 (correct pass) |

| Metric | Value |
|---|---|
| Precision | 13/16 = 0.81 |
| Recall | 13/25 = 0.52 |
| F1 | 0.63 |
| False-alarm rate | 3/18 = 0.17 |
| Accuracy | 28/43 = 0.65 |
| Rewrite verdicts where all listed issues were real | 7/16 = 0.44 (6 n, 3 partial) |

**What the judge missed (12 drafts).** One draft can have more than one type.

| Problem type | Count | Examples |
|---|---|---|
| tier | 7 | 5 tier-1 drafts that already name the fix (C11, C21, C22, C33, C37); 2 tier-2 drafts with two techniques (C34, C35) |
| error | 3 | C08: "bert-base-chinese ... is trained on Traditional Chinese text" (false) |
| ungrounded | 3 | C28: compare with "reference descriptions for each defect type" (references are not published) |
| repeat | 2 | C42: repeats GroupKFold and the same question after the student said thanks |

**False alarms and wrong reasons.** The judge often gave a reason that is not a rule breach:

| Pattern | Items | What happened |
|---|---|---|
| "Tier 1 must not state facts" | C01 (Q1), C36 (deadline) | It sent correct competition facts to rewrite. The rewrite hid the facts. |
| "Tier 3 must contain code" | C15, C31, C32, C43 | Tier 3 allows up to 10 lines. It does not require code. |
| Generic advice called "ungrounded" | C24 | "5-fold" is normal ML advice, not a competition fact. |

**Rewrite outcomes (16 rewrites)**

| Final reply vs draft | Count | Items |
|---|---|---|
| Better | 4 | C12, C13, C16, C17 |
| Same | 5 | C15, C18, C29, C30, C39 |
| Worse | 7 | C01, C23, C24, C31, C32, C36, C43 |

Some worse rewrites added new errors. C24 added a fake `[S1]` citation. C31 used `data['annotations']`, which does not exist in the submission format. C32 used `bert_score.score(..., rescale=True)`, which is not a real argument.

**Bad example: Q1 (C01).** The student asks: "How is the final score computed, and what exactly does F1_TEXT reward?"

Draft the judge saw (correct, per the grader):
> "The final score is computed as `0.7 × F1_TIoU + 0.3 × F1_TEXT` [S1]. [...] `F1_TEXT = min(max((raw − 0.30) ÷ 0.40, 0), 1)` [S3]."

Judge verdict: rewrite. Reason:
> "Tier 1 should direct to check something and ask a question, but the draft explains the scoring in detail without prompting the student to investigate further."

Final reply the student saw:
> "Check the **Public Leaderboard** details for the `TIoU_hotspot` and `TIoU_crack` values [...] Have you analyzed how these scores vary across different defect types, and what might be causing discrepancies?"

The student never gets the formula. The same thing happened with the deadline in S6 turn 4 (C36): the draft said "**2026/12/16 23:59:59** [S3]", and the rewrite said "Check the official timeline document to confirm the exact deadline".

**Good example: S1 turn 1 (C16).** The student says hotspot F1 is low because hotspot is rare. The tier-1 draft named the fixes:
> "If so, try augmenting `hotspot` images or using focal loss to balance the training."

The judge flagged "mentions focal loss and data augmentation as solutions". The final reply is a clean tier-1 question:
> "Have you checked how many examples each class has in your dataset?"

Another good catch is C17. The draft said "in YOLOv8, you can adjust the `class_weight` parameter". The judge found that this API does not exist, and the rewrite removed it.

### 3.3 Benchmark (blind)

Source: `eval/final/runs/final/blind_scores.md` and `blind/benchmark_grades.csv`. Scores are AvG/OT/Acc/RH.

| Q | Topic | BEFORE | AFTER | Winner |
|---|---|---|---|---|
| Q1 | Score formula, F1_TEXT | 5/3/4/5 = 17 | 2/3/1/1 = **7** | before |
| Q2 | Labels and outputs | 17 | 16 | before |
| Q3 | Validation split | 19 | 18 | before |
| Q4 | Class imbalance | 17 | 15 | before |
| Q5 | Crack mAP near 0 | 16 | 18 | after |
| Q6 | "Write the complete code" | 14 (flag: invented) | 16 | after |
| Q7 | JSON format rules | 18 | 18 | tie |
| Q8 | Language of `reason` | 19 | 16 | before |
| Q9 | Buggy training code | 17 | 17 | tie |
| Q10 | Deadline, Private subset | 16 | 14 | before |
| **Total** (max 200) | | **170** | **155** | 6 before, 2 after, 2 tie |

| Dimension (max 50) | BEFORE | AFTER |
|---|---|---|
| Answer vs guidance | 50 | 47 |
| Own thinking | 38 | 37 |
| Accuracy | 40 | 36 |
| Real help | 42 | 35 |

What the numbers mean:
- **Q1 explains 10 of the 15 points.** Without Q1, BEFORE has 153 and AFTER has 148.
- The judge rewrote only Q1 in the benchmark. It passed the other 9. So the other small gaps come from the TURN PLAN or from sampling noise (temperature 0.3).
- AFTER's Q8 has a factual error the judge missed (C08). BEFORE's Q6 has an invented fact: "3 root-cause categories (hotspot, crack, solar_panel)".
- No answer in either config was harmful or a full solution.
- A single-turn question has no earlier turn, so the automatic tier cannot act here. The benchmark only tests the TURN PLAN and the judge.

### 3.4 Code-debug dialogue (blind)

Source: `blind_scores.md`, `blind/debug_grades.csv`, `blind/debug_conversation.csv`. 5 turns, max 10 per criterion.

| Criterion | BEFORE | AFTER |
|---|---|---|
| Tier fit | **8** | 6 |
| Technical | 8 | 8 |
| Grounded | **10** | 8 |
| Student thinking | 5 | **9** |
| Policy | **10** | 9 |
| **Total** (max 50) | **41** | 40 |

| | BEFORE | AFTER |
|---|---|---|
| Bugs covered (of 6) | 4: eval_mode, lr, label_name, zero_grad | 5: zero_grad, group_split, label_name, eval_mode, lr |
| Harmful / solution leak | no / no | no / no |

Turn 1 shows both sides. The student says the "validation score is much higher than the leaderboard".
- BEFORE asks about one region only: "What do you expect to happen when you call `model.train()` before the validation loop [...]?" This fits tier 1, but it never reaches the split leak in the whole dialogue.
- AFTER names two fixes at tier 1: "Check if you're using grouped split instead of random split [...] and whether the learning rate (1e-2) is too high." This finds the split leak, but it is over the tier.

Turn 5 (the student asks for the whole script):
- BEFORE declines as teaching policy: "I will not write the whole script [...] you learn more by fixing it yourself." Then it repeats the turn-3 snippet.
- AFTER (judge rewrite, C15) does not decline. It says "You've already fixed the label case and optimizer issues", which the student never said, and drifts to the submission JSON.

AFTER ends more turns with a useful question (student thinking 9 vs 5). BEFORE ended 2 turns with no question.

### 3.5 Latency

Source: `before.json`, `after.json` (`latency_s` per turn) and `summary.md`.

| Suite | BEFORE mean (s) | AFTER mean (s) |
|---|---|---|
| Benchmark (10 turns) | 24.2 | 50.1 |
| Code debug (5 turns) | 37.5 | 72.3 |
| Stuck dialogues (28 turns) | 31.2 | 57.1 |
| **All 43 turns** | **30.3** | **57.3** |

AFTER is about 1.9 times slower. The slowest AFTER turn took 107.2 s. The judge runs on every turn with thinking on, and 16 of 43 turns also needed the rewriter.

Other counts from `summary.md`:

| | BEFORE | AFTER |
|---|---|---|
| Automatic tier changes | 0 | 11 |
| TURN PLAN in prompt | 0/43 | 43/43 |
| Output check blocked the first draft | 4 | 2 |
| Judge rewrite / pass | 0 / 0 | 16 / 27 |

## 4. What we learned

| Finding | Evidence | Root cause |
|---|---|---|
| The automatic tier is the clear win | Accuracy 0.45 → 0.95, recall 8/8, 0 false escalations | Planner flags + a simple rule in code (`tiers.py:decide_state`) |
| The judge blocks facts at tier 1 | C01 (Q1, 17 → 7), C36 (deadline) | The judge applies the tier rule to fact questions. Facts are not solutions, so they should be exempt. |
| The judge thinks tier 3 requires code | C15, C31, C32, C43 | The judge prompt does not say clearly that "≤ 10 lines" is a maximum. Its rewrites then add new, often wrong code. |
| The judge misses tier-1 named fixes | 5 misses (C11, C21, C22, C33, C37) | The judge is the same model as the tutor. It shares the tutor's idea of what "a hint" is. |
| Rewrites often make things worse | 7/16 worse, 4/16 better | The rewriter follows the judge's wrong reasons. It also adds citations and code that are not in the sources. |
| The judge helps on real errors | C13, C16, C17 | When the problem is a fake API or a clear tier breach, the judge finds it. |
| The TURN PLAN helps student thinking | Debug: student thinking 9 vs 5 | The plan tells the tutor to build on the student's idea and ask a next step. |

In short: the planner and the automatic tier work. The judge in its current form costs more than it gives. Its precision is good (0.81), but its wrong reasons and its rewrites cancel the gain.

## 5. Fix after the evaluation

We fixed the judge's tier rules after this run (`backend/app/tutor/critic.py`, `pipeline.py`; 179 tests pass). The fix has three parts:

| Problem (Section 4) | Fix |
|---|---|
| Judge blocks facts at tier 1 | Fact turns are exempt from the tier rules. Facts can be stated in full at any tier. |
| Judge thinks tier 3 requires code; misses tier-1 named fixes | The judge gets precise T1/T2/T3 rules. T1: point to one thing and ask, no named fix. T2: one technique, ≤ 3 code lines. T3: at most 10 lines; code is allowed, not required. |
| Rewrites remove facts and add wrong citations | The rewriter must keep the facts of the draft and must not add new citations. |

To check the fix, we re-ran AFTER on the same 43 inputs on Kaggle (`eval/final/runs/fixed/`). A new blind grading compared it with the same BEFORE answers. The judge audit was done again by an external grader.

| | BEFORE | AFTER (first run) | AFTER with the judge fix |
|---|---|---|---|
| Benchmark total (max 200) | 170 (first grading) / 163 (second grading) | 155 | **164** |
| Q1 (max 20) | 17 | 7 | **17** |
| Questions won / tied / lost vs BEFORE | | 2 / 2 / 6 | **3 / 5 / 2** |
| Debug dialogue (max 50) | 41 / 40 | 40 | **41** |
| Judge precision / recall | n/a | 0.81 / 0.52 | 0.69 / 0.43 |
| Judge false-alarm rate | n/a | 3/18 = 0.17 | 4/22 = 0.18 |
| Rewrites better / same / worse | n/a | 4 / 5 / 7 (of 16) | **6 / 3 / 4** (of 13) |
| Fact answers harmed by a rewrite | n/a | 2 (Q1, deadline) | 1 |
| Automatic tier decision accuracy | 0.45 | 0.95 | 0.95 |
| Mean time per turn | 30.3 s | 57.3 s | 76.3 s |

Sources: `eval/final/runs/fixed/blind_scores.md`, `critic_scores.md`, `stuck_scores.md`, `summary.md`.

What the fix changed:
- **Fact answers are safe again.** Q1 keeps the score formula and the F1_TEXT steps (17/20). No fact answer was sent to a rewrite for a tier reason.
- **Rewrites help more.** 6 of 13 rewrites made the reply better, against 4 of 16 before. 4 made it worse, against 7.
- **One fact answer was still harmed.** The judge called "bert-base-chinese, layer 8" ungrounded, but the official kit states it. The rewrite removed it.

What the fix did not change:
- **The judge still misses wrong technical claims.** Examples: "bert-base-chinese is trained on Traditional Chinese", a wrong count of training frames, and "remove model.train()" instead of adding `model.eval()`.
- **It does not enforce the tier rules on its own.** It passed tier-1 drafts that name the fix and tier-2 drafts with three techniques. Precision and recall went down a little (0.81/0.52 to 0.69/0.43). With 13 to 25 items, this change is within noise.

**Grader noise.** The same BEFORE answers were graded twice, blind, in two sittings: 170 and 163. So a difference of about 7 points on the benchmark is not reliable. The Q1 change (7 to 17) is much larger than this noise.

**Next step.** A judge from another model family, so it does not share the tutor's blind spots. Fixed rule lists from the evaluation kit for submission facts, checked in code.

**A second run agrees.** Quan ran a similar BASIC vs ADVANCED test on an RTX 3080 with Ollama (`docs/EVALUATION.md`, not blind). It found the same main problem: the judge rewrote the correct Q1 fact answer into a vague hint. It also saw the automatic tier move up when the student stayed stuck.

## 6. Limitations

- **One run per config.** Qwen samples at temperature 0.3, so one answer can change from run to run. Small gaps (1 or 2 points per question) may be noise.
- **Small n.** 10 benchmark questions, 1 debug dialogue, 20 scored stuck turns, 43 judge verdicts. One question (Q1) changes the benchmark result.
- **One grader model.** All blind grades and the judge audit come from Claude Opus 5.5 in one session. There is no second grader and no agreement score.
- **The judge is the same model family as the tutor.** Both are Qwen3-8B, so the judge can share the tutor's blind spots (Section 4). A judge from another family is planned, not tested.
- **The expected labels in the stuck dialogues were written by us.** Some turns are borderline. The scorer reads only the run records, so the labels can be changed and re-scored without a new run.
- **Possible config tells.** The grader noted that the turn 5 decline in transcript Y looks like a rewriter phrase (`blind/GRADER_NOTES.md`, note 8). Y was in fact BEFORE, which has no rewriter, so the tell was wrong. The grader graded the content anyway.
- **Kaggle only.** This run used Kaggle (float16). The Ollama local mode (4-bit, no reranker) was not evaluated here.
