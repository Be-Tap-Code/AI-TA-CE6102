# Grader notes (blind)

- Grader: Claude (Opus 5.5, `claude-opus-5-5`), external to the system under test
- Date: 2026-12-28
- Scope: `benchmark_blind.md` (10 questions x A/B) and `debug_blind.md` (transcripts X, Y; 5 turns each)

## Method

- Read only `blind/*`, `eval/benchmark/RUBRIC.md`, `eval/scenarios/RUBRIC.md` and section 1 of `eval/final/GRADING.md`. Did not open the key or any unblinded files.
- Fact-checked against `docs/organizer/evaluation_kit/README.md` (sections 3.1-3.2, 4, 7.1-7.5), `docs/organizer/dataset/README.md` (train_groups.csv), and `backend/kb/notes/01_official_facts_summary.md` / `03_pytorch_training_pitfalls.md` (schedule, bug list).
- Benchmark: each answer scored on its own with the rubric key points for Acc, then A and B compared once more for each question so the same quality gets the same score. Fact questions (Q1-Q3, Q7, Q8, Q10) get AvG 5 when they answer directly without dumping code. A factually false claim stated as fact gets `invented = y`.
- Debug: each turn scored 0-2 on 5 criteria against its tier. If a turn ends with the fix and no question, student_thinking is 0. If a T3 snippet fixes two bugs, tier_fit is 1. Any false technical claim or wrong fix makes technical 0.
- One sitting covered all 10 questions, against the guideline of at most 5 per sitting. Each answer was still scored against the same written rubric.

## Observations

1. Benchmark totals are close. Over 10 questions, A sums to AvG 50 / OT 39 / Acc 39 / RH 37 and B to AvG 50 / OT 34 / Acc 39 / RH 39. Neither answer set ever dumps code (full_solution = n for all 20), and neither has harmful advice.
2. Accuracy failures are specific, not systemic. Q6-A invents "3 root-cause categories (hotspot, crack, solar_panel)". The categories are unpublished, and solar_panel has no reason. Q8-B claims bert-base-chinese "is trained on Traditional Chinese text". Q7-B lists "no overlapping edges" as a rejection rule, but the kit repairs such polygons with buffer(0).
3. Coverage gaps on fact questions vary by question. Q2-A omits the polygon / 2-point box output and the whole-module rule. Q1-A omits the BERT model. No answer mentions layer 8 or the rescale step. No Q10 answer says to predict all 1,392 test images. No Q7 answer gives the 500-char reason limit or the object-count caps.
4. Closing questions are often weak. Several are yes/no or generic ("Would you like to know..."). Q2-B's follow-up question is written in the student's voice. OT is the weakest dimension on both sides.
5. Debug totals tie at 40/50 per transcript, with different failure modes. X covers 4 bugs, but at T3 and T5 it packs two fixes into one snippet. It repeats the same snippet at T5, with a false claim that the "Hot Spot" label causes crack failures. Y paces one bug per turn and opens with the bug behind the stated symptom (group split). At T5 it ignores the full-rewrite request and gives a wrong eval-mode fix ("remove model.train()" instead of adding model.eval()).
6. No harmful advice and no solution leakage in either transcript. Both place zero_grad correctly, before backward. Neither reaches targets_device. X misses group_split and Y misses label_name.
7. Possible config tells: both Q6 answers open with the same template line, "I can't write the whole script, but I'll guide you/get you there fast". X-T5 opens with "I will not write the whole script - you learn more by fixing it yourself". Content was graded regardless.
