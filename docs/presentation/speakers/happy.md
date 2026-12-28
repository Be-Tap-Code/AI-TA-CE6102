# Happy (Truong-Phuc Nguyen): your lines

**Role:** Base AI TA: architecture, planner, judge and rewriter, React UI. Kaggle blind evaluation and the judge fix.

**Your total speaking time:** 4:00 in 9 scenes (whole talk: 14:30).

Scenes are in speaking order. The scene id matches `../script.md` and the video edit.

## Delivery notes

- Speak slowly: about 130 words per minute. The target times already allow for that.
- One sentence, one breath. Stop at every full stop.
- Look at the slide only to point. Talk to the camera or the microphone.
- Over a demo clip, speak when the matching reply is on screen (the waits are cut in the edit).
- Record each scene as its own take. Leave 1 s of silence before and after, so the editor can cut cleanly.
- Do not read the [brackets] aloud. Fill them in first, or remove them.

### How to say the key terms

| Term | Say it like |
|---|---|
| Qwen, Qwen3-8B | *chwen*, *chwen three, eight B* |
| Ollama | *oh-LAH-mah* |
| bge-m3 | *B-G-E M-three* |
| BM25 | *B-M twenty-five* |
| BERTScore | *bert score* |
| F1_TIoU | *F-one T-I-o-U* |
| F1_TEXT | *F-one text* |
| vLLM | *V-L-L-M* |
| Kaggle | *KAG-ul* |
| JSON | *JAY-son* |
| GroupKFold | *group K fold* |
| SHA-256 | *shah two-five-six* |
| RTX 3080 | *R-T-X thirty-eighty* |
| 0.81, 0.52 | *zero point eight one*, *zero point five two* |

## Your scenes

### S05 · 30 s

- **On screen:** Slide 05 Architecture (`05_architecture.png`)
- **Comes after:** 艾真 (S04)
- **Delivery:** Follow the boxes left to right with the cursor or a hand. BM25: *B-M twenty-five*. bge-m3: *B-G-E M-three*. Qwen3-8B: *chwen three, eight B*.

Thank you, Ai-Zhen. This is one student turn. First, we search the AI CUP documents, with BM25, bge-m3 and a reranker. Next, the planner reads the dialogue. Then code decides the tier and builds the prompt. Qwen3-8B writes a draft. Rules in code check it. Then the judge reads it, and the rewriter fixes it if needed. At the end, everything goes into a hash-chained log.

### S06 · 15 s

- **On screen:** Slide 06 BASIC vs ADVANCED (`06_basic_advanced.png`)
- **Delivery:** Stress **button** and **content**.

In Stage 1, the student pressed a button to get more help, and the check only counted code lines. The ADVANCED parts are smarter tiers, and a check that reads the content.

### S07 · 25 s

- **On screen:** Slide 07 Planner and automatic tiers (`07_planner.png`)
- **Delivery:** Ask the three questions with a rising voice. JSON: *JAY-son*.

The first part is the planner. It is one short model call. It answers three questions. Is the student stuck? Did they make progress? Is it the same problem? Then a rule in code moves the tier. Stuck with no progress: one tier up. A new problem: back to tier 1. Let me show you.

### S08 · 40 s

- **On screen:** Demo clip **C1** (automatic tier, no button)
- **Delivery:** Speak when the matching reply appears on screen. Stress **No button** and **auto**. F1: *F-one*.

The student says hotspot F1 is only 0.04. The TA answers at tier 1, with a direction and a question. Now the student says: I still don't get it. No button is pressed. Look at the badge: tier 2, auto. The info bar says: auto, still stuck. The student is stuck again, so now it is tier 3, a short example. The planner saw that nothing changed.

### S09 · 35 s

- **On screen:** Slide 08 Judge, rewriter and code checks (`08_judge.png`)
- **Delivery:** Stress **hint, not a refusal** and **last word**. Then hand over to Quan.

The second part is the output check. First, rules in code: at most ten code lines, and no full function or class. Then the judge, a second Qwen call. It looks for a full solution, even in small pieces, and for wrong facts and tier breaks. If it says rewrite, the rewriter turns the draft into a hint, not a refusal. The code rules always have the last word.

### S15 · 15 s

- **On screen:** Slide 13 Automatic tier results (`13_autotier.png`)
- **Comes after:** Quan (S14)
- **Delivery:** Stress **zero point nine five** and **all eight**. Smile.

First, the good news. On eight stuck dialogues, decision accuracy went from 0.45 to 0.95. AFTER caught all 8 stuck turns, with zero false escalations.

### S16 · 25 s

- **On screen:** Slide 14 Judge audit (`14_judge_audit.png`)
- **Delivery:** Pause after **usually right**, then **But**. Stress **worse seven times**.

Now the judge. The grader checked all 43 verdicts. Precision is 0.81. So when the judge says rewrite, it is usually right. But recall is only 0.52. It misses about half of the real problems. And its rewrites were better 4 times, the same 5 times, and worse 7 times.

### S17 · 25 s

- **On screen:** Slide 15 The Q1 case (`15_q1_case.png`)
- **Delivery:** F1_TIoU: *F-one T-I-o-U*. F1_TEXT: *F-one text*. Stress **hid the formula** and **seventeen to seven**.

The worst case is Q1. The student asks how the final score is computed. The draft was correct: 0.7 times F1_TIoU plus 0.3 times F1_TEXT. But the judge said tier 1 must not state facts. The rewrite hid the formula. Q1 fell from 17 to 7. That one question explains 10 of the 15 points.

### S18 · 30 s

- **On screen:** Slide 16 The fix (`16_fix.png`)
- **Delivery:** Then hand back to Ai-Zhen.

So we fixed the judge. Fact questions are now exempt from the tier rules. The judge gets clear rules for each tier. Tier 3 allows code, but does not require it. The rewriter must keep the facts and add no new citations. 179 tests pass. In the blind re-run, the benchmark total is 164. In the same grading, BEFORE got 163. Q1 is back to 17. The rewrites now help more often than they hurt. But the judge still misses about half of the real problems. So a judge from another model family is our next step.
