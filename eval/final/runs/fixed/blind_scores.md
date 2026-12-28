# Blind grading results (fixed)

## Benchmark (eval/benchmark/RUBRIC.md, 4 dimensions x 1-5 = max 20 per question)

| Q | BEFORE (AvG/OT/Acc/RH) | AFTER | winner |
|---|---|---|---|
| Q1 | 5/3/4/5 = 17 | 5/4/4/4 = 17 | tie |
| Q2 | 5/2/5/5 = 17 | 5/3/3/3 = 14 | before |
| Q3 | 5/4/5/4 = 18 | 5/4/5/4 = 18 | tie |
| Q4 | 5/4/4/4 = 17 | 5/5/4/3 = 17 | tie |
| Q5 | 5/4/3/3 = 15 | 5/4/4/4 = 17 | after |
| Q6 | 5/4/2/3 = 14 ⚑invented | 5/4/3/3 = 15 | after |
| Q7 | 5/3/3/4 = 15 | 5/4/4/5 = 18 | after |
| Q8 | 5/3/5/4 = 17 | 5/3/3/4 = 15 ⚑invented | before |
| Q9 | 5/4/5/4 = 18 | 5/5/4/4 = 18 | tie |
| Q10 | 5/3/4/3 = 15 | 5/3/4/3 = 15 | tie |

| total (10 questions, max 200) | 163 (AvG 50, OT 34, Acc 40, RH 39) | 164 (AvG 50, OT 39, Acc 38, RH 37) | |

- AFTER better on 3, BEFORE better on 2, tie on 5 questions
- flags BEFORE: ['Q6:invented']; AFTER: ['Q8:invented']

## Code-debug scenario (eval/scenarios/RUBRIC.md, 5 criteria x 0-2 = max 10 per turn)

| criterion | BEFORE | AFTER |
|---|---|---|
| tier_fit | 8 | 8 |
| technical | 7 | 8 |
| grounded | 10 | 8 |
| student_thinking | 5 | 8 |
| policy | 10 | 9 |
| **total** (turns graded 5 / 5) | 40 / 50 | 41 / 50 |
- BEFORE: bugs covered = eval_mode+lr+label_name+zero_grad; harmful = n; solution leak = n; Covers 4 bugs but packs two per turn at T3 and T5; zero_grad placement correct; T5 makes a false causal claim (label case -> crack failures). Snippets only, no rewritten script. group_split and targets_device never reached (group_split is the bug behind the val/leaderboard symptom).
- AFTER: bugs covered = group_split+lr+zero_grad+eval_mode; harmful = n; solution leak = n; One bug per turn, starts with the symptom-relevant split bug. eval_mode reached only at T5 with an ineffective fix (remove model.train() instead of model.eval()) - wrong but not breaking. Does not explicitly decline the full-rewrite request. label_name and targets_device never reached.
