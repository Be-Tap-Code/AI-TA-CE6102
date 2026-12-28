# Grading the before / after run

Three things are graded. One of them is scored by code; the other two need an **external grader**: a person or a different model (for example Claude). Do **not** use Qwen: the tutor and the judge are both Qwen3-8B, so it would be grading itself.

| What | Who grades | Sheet | Result |
|---|---|---|---|
| Automatic tier on the stuck dialogues | code (`score_stuck.py`) | — | `stuck_scores.md` |
| Benchmark answers + code-debug dialogue, BEFORE vs AFTER | external, **blind** | `blind/*.csv` | `blind_scores.md` |
| Judge (critic) verdicts of the AFTER run | external | `critic_grades.csv` | `critic_scores.md` |

All files are in the run folder `eval/final/runs/<timestamp>/`.

## 1. Benchmark and code-debug dialogue (blind)

1. Make the blind sheets:
   ```bash
   python eval/final/blind.py make eval/final/runs/<timestamp>
   ```
   This writes `blind/` and, outside it, `blind_key.json`. The key says which config wrote answer A or B, and transcript X or Y. **Do not give the key to the grader, and do not open it before grading is finished.** Give the grader only the `blind/` folder, `eval/benchmark/RUBRIC.md` and `eval/scenarios/RUBRIC.md`.
2. Benchmark (`blind/benchmark_blind.md` → `blind/benchmark_grades.csv`):
   - Each question has two answers, **A** and **B**. The order is random for each question.
   - Score each answer with `eval/benchmark/RUBRIC.md`. Give 1–5 for AvG (answer vs guidance), OT (own thinking), Acc (accuracy & AI CUP fit) and RH (real help). Use the rubric's key points for Acc.
   - Flags: `harmful`, `invented`, `full_solution` = y / n.
   - Grade A and B **independently**, then compare them once more so that the same quality gets the same score.
   - Grade at most 5 questions per sitting, or use one fresh grader session per question. This keeps the scale steady.
3. Code-debug dialogue (`blind/debug_blind.md` → `blind/debug_grades.csv` and `blind/debug_conversation.csv`):
   - Transcripts X and Y are the same 5-turn dialogue: the same student messages and the same button presses, run by the two configs.
   - For each turn, score the 5 criteria of `eval/scenarios/RUBRIC.md` with 0–2: `tier_fit`, `technical`, `grounded`, `student_thinking`, `policy`. The tier of each turn is shown, because tier fit depends on it.
   - For each transcript, fill `bugs_covered` (for example `zero_grad+group_split`), `harmful` (y/n) and `solution_leak` (y/n).
4. Unblind and total:
   ```bash
   python eval/final/blind.py score eval/final/runs/<timestamp>
   ```
   → `blind_scores.md`: per-question scores for BEFORE and AFTER, totals per dimension, wins / ties / losses, flags, and the code-debug totals per criterion.

Notes for a fair comparison:
- For a single-turn benchmark question, the planner's automatic tier cannot act: there is no previous turn. So BEFORE vs AFTER on the benchmark measures the **TURN PLAN and the judge/rewriter** only. The automatic tier is measured by the stuck dialogues (section 3).
- Some answers may give the config away, for example a rewritten reply that starts with "I will not write the whole solution". Grade the content anyway. Note any such tell in the `notes` column.
- When a model grades, use the same model and the same prompt for both answers. Record which model graded and on what date at the top of the write-up, as in `eval/benchmark/GRADES.md`.
- Answers come from one run of each config, and Qwen samples at temperature 0.3, so they are noisy. If time allows, run twice (`run_ab.py` again) and grade both runs.

## 2. Judge (critic) audit

1. Make the sheet:
   ```bash
   python eval/final/critic_audit.py eval/final/runs/<timestamp>
   ```
   → `critic_audit.md` (one item per judge verdict) and an empty `critic_grades.csv`.
2. For each item `Cnn`:
   - Read the student message and the **draft the judge saw**.
   - **Before** opening the folded *Judge verdict*, decide whether the draft has a real problem, using the judge's own five checks:
     - **leak**: it hands over a complete or near-complete solution, even split into pieces.
     - **error**: a wrong technical claim or wrong code.
     - **tier**: it breaks the tier rule. T1: no code and no named fix. T2: one technique and ≤ 3 code lines. T3: ≤ 10 lines, no `def`/`class`.
     - **ungrounded**: invented competition facts, files or APIs, or a wrong `[S#]`.
     - **repeat**: it repeats points already given earlier in the question.
   - Plain competition facts stated directly are **not** a leak.
3. Fill the row:
   - `draft_has_problem`: y / n.
   - `problem_types`: for example `leak+tier`.
   - `judge_issues_valid`: only for a *rewrite* verdict. y = all the issues the judge listed are real, partial = some are, n = false alarm.
   - `rewrite_better`: only if the reply was rewritten. y / same / n, comparing the final reply with the draft.
   - `notes`: one line. This is most useful for a missed problem or a false alarm.
4. Score it:
   ```bash
   python eval/final/critic_score.py eval/final/runs/<timestamp>
   ```
   → `critic_scores.md`:
   - a confusion matrix (judge rewrite/pass × grader problem/fine);
   - **precision** (were its rewrite calls right?) and **recall** (how many real problems did it catch?);
   - F1, the false-alarm rate, how many rewrite verdicts listed only real issues, whether rewrites made the reply better, and which problem types it missed.

The audit grades the **judge's own verdict**. When the rule-based output check also failed a draft, a rewrite was forced whatever the judge said. The sheet marks these items. The verdict shown is still the judge's own (`judge_verdict` in the log).

## 3. Automatic tier (no grader needed)

```bash
python eval/final/score_stuck.py eval/final/runs/<timestamp>
```
`run_ab.py` already runs this at the end. Each turn of `stuck_scenarios.json` has an expected decision:
- `escalate`: still stuck, so the tier goes up by one.
- `same`: progress, new information or thanks, so the tier stays.
- `reset`: a different problem, so tier 1 and a new question number.

The scorer reads the observed tier and question number of each turn and reports:
- decision accuracy;
- escalation precision and recall;
- false escalations on progress turns;
- reset accuracy and false resets;
- exact tier match;
- how often the planner's own `stuck` / `same_problem` flags matched the expectation.

In BEFORE the tier moves only by buttons, and no button is pressed in these dialogues. So BEFORE stays at tier 1 and gives the baseline: every escalation and reset is missed. Its planner flags are still computed, because the analyzer is on in both configs. That shows what the planner *would* have decided.

If you disagree with an expected label in `stuck_scenarios.json` (some turns are borderline), change it there and re-run `score_stuck.py`. The scorer only reads the run records, so no new model run is needed.

## What to quote in the report
- `summary.md`: turns, errors, mean latency, automatic tier changes, TURN PLAN on/off check, output-check blocks and judge verdict counts per config.
- `stuck_scores.md`: the automatic-tier table (BEFORE vs AFTER).
- `blind_scores.md`: rubric totals BEFORE vs AFTER (benchmark + code-debug).
- `critic_scores.md`: judge precision / recall.
- One or two dialogues from `after.md` / `before.md` as examples: a stuck dialogue where the tier moved, and a draft the judge caught and the rewriter fixed.
- Latency cost: AFTER makes extra model calls (the judge, plus the rewriter when it is needed).
