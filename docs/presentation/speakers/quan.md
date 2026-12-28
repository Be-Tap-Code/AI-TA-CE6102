# Tran Minh Quan: your lines

**Role:** Ollama local mode, info bar, blocked-draft log, real-GPU testing and fixes, RTX 3080 evaluation.

**Your total speaking time:** 3:30 in 5 scenes (whole talk: 14:30).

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

### S10 · 50 s

- **On screen:** Slide 09 Local mode and extras (`09_extras.png`)
- **Comes after:** Nguyen Truong Phuc (S09)
- **Delivery:** Kaggle: *KAG-ul*. Say the setting slowly: *A-I-T-A provider equals ollama*. Stress **one PC**.

Thank you, Phuc. The base needs three Kaggle accounts and their GPU time. That is hard for a demo. So I added a local mode. One setting, AITA provider equals ollama, runs the whole system on one PC. It uses qwen3 8B and bge-m3, and needs about 10 gigabytes of GPU memory. I also fixed problems from the first real run. For example, the first question took 116 seconds. Now the models load at start-up, and it takes 25.8 seconds. And I added two features from You-Xuan's ideas: an info bar under each answer, and a log of every blocked draft.

### S11 · 55 s

- **On screen:** Demo clip **C2** (full-code request at tier 3: blocked draft, rewrite, info bar)
- **Delivery:** Pause 1 s when the info bar is zoomed. Point to each field as you name it. TODOs: *to-dos*.

Here the student is at tier 3 and asks for the complete training script. The code rules passed the draft, but the judge found errors in it and asked for a rewrite. Look at the badges: rewritten, and revised by critic. The student gets a two-line example and a question, not the full script. Now look at the info bar. It shows the tier and why. It shows that the code check passed. It shows the judge verdict, the time, the model, and the sources with their scores. So the student and the teacher can see every check.

### S12 · 45 s

- **On screen:** Slide 10 Evaluation method and the RTX 3080 run (`10_eval_method.png`)
- **Delivery:** RTX 3080: *R-T-X thirty-eighty*. Stress **not blind**.

Now, how did we test it? We compared BEFORE and AFTER. BEFORE works like Stage 1. AFTER has all the ADVANCED parts. Same code, same documents, same model. We ran two tests. I ran the first one on my RTX 3080 with Ollama. On the ten Stage 2 questions, the score went from 146 to 150 out of 200. Real help went from 2.9 to 3.3. The tier also moved up on its own when the student stayed stuck. But this run was not blind. So Nguyen Truong Phuc ran a bigger, blind test on Kaggle.

### S13 · 30 s

- **On screen:** Slide 11 Kaggle blind run: totals (`11_kaggle_totals.png`)
- **Delivery:** Stress **blind** and **went down**. Do not rush the numbers.

On Kaggle, each config got the same 43 turns. Claude Opus 5.5 graded the answers blind. It did not know which answer came from which config. We did not use Qwen as the grader, because it would grade its own answers. Here are the totals. In the first run, the benchmark went down, from 170 to 155. The debug dialogue was almost a tie, 41 and 40. Nguyen Truong Phuc will show why, and what we fixed.

### S14 · 30 s

- **On screen:** Slide 12 Latency (`12_latency.png`)
- **Delivery:** Read decimals as *thirty point three*, *fifty-seven point three*.

There is also a cost. AFTER is slower. The mean time per turn went from 30.3 seconds to 57.3 seconds, about 1.9 times slower. The judge runs on every turn, with thinking on. On my RTX 3080, one turn takes 19 to 42 seconds, and it uses about 10 of 20 gigabytes of GPU memory. Nguyen Truong Phuc will now explain the results.
