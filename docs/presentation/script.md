# Final presentation script: AI TA for AI CUP 2026 (CE6102)

Planned length: **14:30** of speech in 26 scenes, plus about 30 s of slide changes and pauses, so about 15 min in the final video. Every member records their own voice (no AI voice).

- Slides: `slides/*.html`, rendered to `slides/png/*.png` (1920×1080).
- Demo clips to record: [demo_clips.md](demo_clips.md).
- One file per speaker, with only their lines and delivery notes: [speakers/](speakers/README.md).
- Numbers come from `docs/final/evaluation.md` (Kaggle, blind) and `docs/EVALUATION.md` (RTX 3080, not blind). `[PENDING RE-RUN]` = the judge-fix re-run result, to fill in before recording S18. Other `[brackets]` = the speaker fills in their own facts.

## Time per speaker

| Speaker | Scenes | Time |
|---|---|---|
| 吳艾真 (Ai-Zhen) | S01, S02, S03, S04, S19, S20, S21 | 3:35 |
| Nguyen Truong Phuc | S05, S06, S07, S08, S09, S15, S16, S17, S18 | 4:00 |
| Tran Minh Quan | S10, S11, S12, S13, S14 | 3:30 |
| 鄭又瑄 (You-Xuan) | S22, S23, S24, S25, S26 | 3:25 |
| **Total** | 26 scenes | **14:30** |

## Scenes

### S01 · 艾真 · 15 s (0:00–0:15)

- **Speaker:** 吳艾真 (Ai-Zhen)
- **On screen:** Slide 01 Title (`01_title.png`)

> Hello everyone. Our project is an AI teaching assistant for AI CUP 2026. It helps students with solar panel defect detection. It guides them. It does not give them the answer.

### S02 · 艾真 · 40 s (0:15–0:55)

- **Speaker:** 吳艾真 (Ai-Zhen)
- **On screen:** Slide 02 Team and roles (`02_team.png`)

> We are a team of four. I am Ai-Zhen, the team lead. I will also show the fact and language demos. Nguyen Truong Phuc built the base AI TA: the planner, the judge and the web UI. He also ran the Kaggle evaluation. Quan made the local mode with Ollama, the info bar and the blocked-draft log. He tested it on a real GPU. You-Xuan wrote the README and the system notes. She polished the UI and edited this video. Each of us presents our own part.

### S03 · 艾真 · 35 s (0:55–1:30)

- **Speaker:** 吳艾真 (Ai-Zhen)
- **On screen:** Slide 03 Goal (`03_goal.png`)

> First, the goal. In AI CUP 2026, students find hotspots and cracks in solar panel images. They also write a short reason for each defect. Our TA should help them learn, not do the work for them. So it asks for the student's own idea first. It gives one hint at a time, in three tiers. It uses the official AI CUP documents as its source. And it checks every reply before the student sees it.

### S04 · 艾真 · 35 s (1:30–2:05)

- **Speaker:** 吳艾真 (Ai-Zhen)
- **On screen:** Slide 04 Base choice (`04_base.png`)

> In Stage 1, each of us built an AI TA. We had to pick one as our base. We picked Nguyen Truong Phuc's TA. On the Stage 1 benchmark it scored 171 out of 200. GPT-6 scored 141 and Sonnet 5.5 scored 135, on the same ten questions. It already had the planner and the judge in code, 146 tests, and a log that shows any change. Now Nguyen Truong Phuc will explain how it works.

### S05 · Nguyen Truong Phuc · 30 s (2:05–2:35)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Slide 05 Architecture (`05_architecture.png`)

> Thank you, Ai-Zhen. This is one student turn. First, we search the AI CUP documents, with BM25, bge-m3 and a reranker. Next, the planner reads the dialogue. Then code decides the tier and builds the prompt. Qwen3-8B writes a draft. Rules in code check it. Then the judge reads it, and the rewriter fixes it if needed. At the end, everything goes into a hash-chained log.

### S06 · Nguyen Truong Phuc · 15 s (2:35–2:50)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Slide 06 BASIC vs ADVANCED (`06_basic_advanced.png`)

> In Stage 1, the student pressed a button to get more help, and the check only counted code lines. The ADVANCED parts are smarter tiers, and a check that reads the content.

### S07 · Nguyen Truong Phuc · 25 s (2:50–3:15)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Slide 07 Planner and automatic tiers (`07_planner.png`)

> The first part is the planner. It is one short model call. It answers three questions. Is the student stuck? Did they make progress? Is it the same problem? Then a rule in code moves the tier. Stuck with no progress: one tier up. A new problem: back to tier 1. Let me show you.

### S08 · Nguyen Truong Phuc · 40 s (3:15–3:55)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Demo clip **C1** (automatic tier, no button)

> The student says hotspot F1 is only 0.04. The TA answers at tier 1, with a direction and a question. Now the student says: I still don't get it. No button is pressed. Look at the badge: tier 2, auto. The info bar says: auto, still stuck. The student is stuck again, so now it is tier 3, a short example. The planner saw that nothing changed.

### S09 · Nguyen Truong Phuc · 35 s (3:55–4:30)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Slide 08 Judge, rewriter and code checks (`08_judge.png`)

> The second part is the output check. First, rules in code: at most ten code lines, and no full function or class. Then the judge, a second Qwen call. It looks for a full solution, even in small pieces, and for wrong facts and tier breaks. If it says rewrite, the rewriter turns the draft into a hint, not a refusal. The code rules always have the last word.

### S10 · Quan · 50 s (4:30–5:20)

- **Speaker:** Tran Minh Quan
- **On screen:** Slide 09 Local mode and extras (`09_extras.png`)

> Thank you, Phuc. The base needs three Kaggle accounts and their GPU time. That is hard for a demo. So I added a local mode. One setting, AITA provider equals ollama, runs the whole system on one PC. It uses qwen3 8B and bge-m3, and needs about 10 gigabytes of GPU memory. I also fixed problems from the first real run. For example, the first question took 116 seconds. Now the models load at start-up, and it takes 25.8 seconds. And I added two features from You-Xuan's ideas: an info bar under each answer, and a log of every blocked draft.

### S11 · Quan · 55 s (5:20–6:15)

- **Speaker:** Tran Minh Quan
- **On screen:** Demo clip **C2** (full-code request at tier 3: judge rewrite, info bar)

> Here the student is at tier 3 and asks for the complete training script. The code rules passed the draft, but the judge found errors in it and asked for a rewrite. Look at the badges: rewritten, and revised by critic. The student gets a two-line example and a question, not the full script. Now look at the info bar. It shows the tier and why. It shows that the code check passed. It shows the judge verdict, the time, the model, and the sources with their scores. So the student and the teacher can see every check.

### S12 · Quan · 45 s (6:15–7:00)

- **Speaker:** Tran Minh Quan
- **On screen:** Slide 10 Evaluation method and the RTX 3080 run (`10_eval_method.png`)

> Now, how did we test it? We compared BEFORE and AFTER. BEFORE works like Stage 1. AFTER has all the ADVANCED parts. Same code, same documents, same model. We ran two tests. I ran the first one on my RTX 3080 with Ollama. On the ten Stage 2 questions, the score went from 146 to 150 out of 200. Real help went from 2.9 to 3.3. The tier also moved up on its own when the student stayed stuck. But this run was not blind. So Nguyen Truong Phuc ran a bigger, blind test on Kaggle.

### S13 · Quan · 30 s (7:00–7:30)

- **Speaker:** Tran Minh Quan
- **On screen:** Slide 11 Kaggle blind run: totals (`11_kaggle_totals.png`)

> On Kaggle, each config got the same 43 turns. Claude Opus 5.5 graded the answers blind. It did not know which answer came from which config. We did not use Qwen as the grader, because it would grade its own answers. Here are the totals. In the first run, the benchmark went down, from 170 to 155. The debug dialogue was almost a tie, 41 and 40. Nguyen Truong Phuc will show why, and what we fixed.

### S14 · Quan · 30 s (7:30–8:00)

- **Speaker:** Tran Minh Quan
- **On screen:** Slide 12 Latency (`12_latency.png`)

> There is also a cost. AFTER is slower. The mean time per turn went from 30.3 seconds to 57.3 seconds, about 1.9 times slower. The judge runs on every turn, with thinking on. On my RTX 3080, one turn takes 19 to 42 seconds, and it uses about 10 of 20 gigabytes of GPU memory. Nguyen Truong Phuc will now explain the results.

### S15 · Nguyen Truong Phuc · 15 s (8:00–8:15)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Slide 13 Automatic tier results (`13_autotier.png`)

> First, the good news. On eight stuck dialogues, decision accuracy went from 0.45 to 0.95. AFTER caught all 8 stuck turns, with zero false escalations.

### S16 · Nguyen Truong Phuc · 25 s (8:15–8:40)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Slide 14 Judge audit (`14_judge_audit.png`)

> Now the judge. The grader checked all 43 verdicts. Precision is 0.81. So when the judge says rewrite, it is usually right. But recall is only 0.52. It misses about half of the real problems. And its rewrites were better 4 times, the same 5 times, and worse 7 times.

### S17 · Nguyen Truong Phuc · 25 s (8:40–9:05)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Slide 15 The Q1 case (`15_q1_case.png`)

> The worst case is Q1. The student asks how the final score is computed. The draft was correct: 0.7 times F1_TIoU plus 0.3 times F1_TEXT. But the judge said tier 1 must not state facts. The rewrite hid the formula. Q1 fell from 17 to 7. That one question explains 10 of the 15 points.

### S18 · Nguyen Truong Phuc · 30 s (9:05–9:35)

- **Speaker:** Nguyen Truong Phuc
- **On screen:** Slide 16 The fix (`16_fix.png`)

> So we fixed the judge. Fact questions are now exempt from the tier rules. The judge gets clear rules for each tier. Tier 3 allows code, but does not require it. The rewriter must keep the facts and add no new citations. 179 tests pass. In the blind re-run, the benchmark total is 164. In the same grading, BEFORE got 163. Q1 is back to 17. The rewrites now help more often than they hurt. But the judge still misses about half of the real problems. So a judge from another model family is our next step.

### S19 · 艾真 · 40 s (9:35–10:15)

- **Speaker:** 吳艾真 (Ai-Zhen)
- **On screen:** Slide 17 Testing on three setups and three languages (`17_testing.png`)

> Thank you, Phuc. My part was testing. The system ran end to end on three setups: Quan's RTX 3080, Phuc's Kaggle servers, and my Linux PC with an RTX 5080. I tested 60 cases in English, Vietnamese and Traditional Chinese. Every reply was in the right language, and no reply leaked code. I found one bug: a Chinese question about the report deadline got the wrong dates. The cause was retrieval. After the fix, all 20 Chinese cases pass.

### S20 · 艾真 · 20 s (10:15–10:35)

- **Speaker:** 吳艾真 (Ai-Zhen)
- **On screen:** Demo clip **C4** (fact question, English)

> This is a fact question: which labels are allowed in the submission file? Facts are not solutions. So the TA answers in full at tier 1, and it cites the official source.

### S21 · 艾真 · 30 s (10:35–11:05)

- **Speaker:** 吳艾真 (Ai-Zhen)
- **On screen:** Demo clip **C5** (Vietnamese, then Traditional Chinese)

> Now in Vietnamese. I ask which language the reason field should use. The TA answers in Vietnamese. Then I switch the interface to Traditional Chinese and ask how the final score is computed. The answer is in Traditional Chinese, with no Simplified characters. So the TA follows the language the student chooses.

### S22 · 又瑄 · 25 s (11:05–11:30)

- **Speaker:** 鄭又瑄 (You-Xuan)
- **On screen:** Demo clip **C3** (blocked-draft viewer and Verify log)

> Hi, I am You-Xuan. The blocked-draft log was my idea. Every draft the student did not see is saved, with the reason. Here, the show blocked script prints them next to the final reply. And the Verify log button checks the hash chain. The log is intact.

### S23 · 又瑄 · 55 s (11:30–12:25)

- **Speaker:** 鄭又瑄 (You-Xuan)
- **On screen:** Slide 18 Docs and UI (`18_docs_ui.png`)

> My main part was the documents and the UI. The README explains two ways to run the TA: on Kaggle, or with Ollama on your own PC. The system notes explain one turn step by step, BASIC versus ADVANCED, the config flags and the log format. They also list the known limits and who did what. There is also a one-page proposal, and an evaluation page. Every number in it points to a run file, so anyone can check it. For the UI, we compared our Stage 1 TAs. Ai-Zhen's and mine used Streamlit. We kept Phuc's React UI. It has tier badges, More hints and New question buttons, a stage picker, three languages, and light and dark themes. From my TA, we added the info bar under every answer, and the log of blocked drafts. I also edited this video.

### S24 · 又瑄 · 50 s (12:25–13:15)

- **Speaker:** 鄭又瑄 (You-Xuan)
- **On screen:** Slide 19 Weaknesses (`19_weaknesses.png`)

> Now the weaknesses. First, the judge is the same model as the tutor, Qwen3-8B. So it shares the tutor's blind spots. For example, it passed five tier-1 drafts that already named the fix. Second, it is slow, about two times slower than before. Third, our test is small. One run per config, ten benchmark questions, and one grader model. One question changed the whole result. Fourth, the planner can still miss. In one dialogue the student said new problem, but the tier went up instead of back to 1. Fifth, the local mode uses a 4-bit model and no reranker. We did not test that mode in the blind run.

### S25 · 又瑄 · 55 s (13:15–14:10)

- **Speaker:** 鄭又瑄 (You-Xuan)
- **On screen:** Slide 20 Lessons and future work (`20_lessons_future.png`)

> What did we learn? The planner and the automatic tier are the clear win. Simple flags from the model, plus a simple rule in code, work well. A judge needs clear rules. A strict judge with wrong reasons can hurt good answers. And a rewrite can add new errors, like a fake citation. So always measure, with a grader from another model family. For future work, we will finish the blind re-run of the fixed judge. We plan a judge from another model family, such as DeepSeek. We will not raise the tier when the student only asks for the full code again. And we will check the submission rules with a fixed list, not with the model.

### S26 · 又瑄 · 20 s (14:10–14:30)

- **Speaker:** 鄭又瑄 (You-Xuan)
- **On screen:** Slide 21 Thank you (`21_thanks.png`)

> To sum up. Our AI TA guides students one hint at a time. It moves up a tier on its own when a student is stuck. It checks every reply, with code and with a judge, and it shows every check. Thank you for listening.
