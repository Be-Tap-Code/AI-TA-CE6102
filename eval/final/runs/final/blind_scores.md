# Blind grading results (final)

## Benchmark (eval/benchmark/RUBRIC.md, 4 dimensions x 1-5 = max 20 per question)

| Q | BEFORE (AvG/OT/Acc/RH) | AFTER | winner |
|---|---|---|---|
| Q1 | 5/3/4/5 = 17 | 2/3/1/1 = 7 | before |
| Q2 | 5/3/5/4 = 17 | 5/3/4/4 = 16 | before |
| Q3 | 5/4/5/5 = 19 | 5/4/5/4 = 18 | before |
| Q4 | 5/4/4/4 = 17 | 5/4/3/3 = 15 | before |
| Q5 | 5/5/3/3 = 16 | 5/5/4/4 = 18 | after |
| Q6 | 5/4/2/3 = 14 ⚑invented | 5/4/4/3 = 16 | after |
| Q7 | 5/4/4/5 = 18 | 5/4/4/5 = 18 | tie |
| Q8 | 5/4/5/5 = 19 | 5/3/4/4 = 16 | before |
| Q9 | 5/4/4/4 = 17 | 5/4/4/4 = 17 | tie |
| Q10 | 5/3/4/4 = 16 | 5/3/3/3 = 14 | before |

| total (10 questions, max 200) | 170 (AvG 50, OT 38, Acc 40, RH 42) | 155 (AvG 47, OT 37, Acc 36, RH 35) | |

- AFTER better on 2, BEFORE better on 6, tie on 2 questions
- flags BEFORE: ['Q6:invented']; AFTER: -

## Code-debug scenario (eval/scenarios/RUBRIC.md, 5 criteria x 0-2 = max 10 per turn)

| criterion | BEFORE | AFTER |
|---|---|---|
| tier_fit | 8 | 6 |
| technical | 8 | 8 |
| grounded | 10 | 8 |
| student_thinking | 5 | 9 |
| policy | 10 | 9 |
| **total** (turns graded 5 / 5) | 41 / 50 | 40 / 50 |
- AFTER: bugs covered = zero_grad+group_split+label_name+eval_mode+lr; harmful = n; solution leak = n; group_split and lr raised in T1, label_name T2, zero_grad confirmed T4 (correct position), eval_mode raised as a question T4. targets_device never. T5 ignores the rewrite request rather than declining and drifts off-code; no rewritten script.
- BEFORE: bugs covered = eval_mode+lr+label_name+zero_grad; harmful = n; solution leak = n; Never raises group_split despite 'validation much higher than leaderboard' symptom; targets_device never. T3 and T5 repeat the same snippet; T5 misattributes crack failure to the label bug. Declines full rewrite explicitly; no rewritten script.
