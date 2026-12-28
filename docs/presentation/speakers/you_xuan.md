# 鄭又瑄 (You-Xuan): your lines

**Role:** README and system notes, UI polish, video editing. Idea: the info bar and the blocked-draft log.

**Your total speaking time:** 3:25 in 5 scenes (whole talk: 14:30).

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

### S22 · 25 s

- **On screen:** Demo clip **C3** (blocked-draft viewer and Verify log)
- **Comes after:** 艾真 (S21)
- **Delivery:** show_blocked: *show blocked*. Stress **did not see** and **intact**.

Hi, I am You-Xuan. The blocked-draft log was my idea. Every draft the student did not see is saved, with the reason. Here, the show blocked script prints them next to the final reply. And the Verify log button checks the hash chain. The log is intact.

### S23 · 55 s

- **On screen:** Slide 18 Docs and UI (`18_docs_ui.png`)
- **Delivery:** Replace the [bracket] with your real UI changes. README: *read me*.

My main part was the documents and the UI. The README explains two ways to run the TA: on Kaggle, or with Ollama on your own PC. The system notes explain one turn step by step, BASIC versus ADVANCED, the config flags and the log format. They also list the known limits and who did what. There is also a one-page proposal, and an evaluation page. Every number in it points to a run file, so anyone can check it. For the UI, we compared our Stage 1 TAs. Ai-Zhen's and mine used Streamlit. We kept Phuc's React UI. It has tier badges, More hints and New question buttons, a stage picker, three languages, and light and dark themes. From my TA, we added the info bar under every answer, and the log of blocked drafts. I also edited this video.

### S24 · 50 s

- **On screen:** Slide 19 Weaknesses (`19_weaknesses.png`)
- **Delivery:** Count First to Fifth on your fingers. Pause 1 s between points.

Now the weaknesses. First, the judge is the same model as the tutor, Qwen3-8B. So it shares the tutor's blind spots. For example, it passed five tier-1 drafts that already named the fix. Second, it is slow, about two times slower than before. Third, our test is small. One run per config, ten benchmark questions, and one grader model. One question changed the whole result. Fourth, the planner can still miss. In one dialogue the student said new problem, but the tier went up instead of back to 1. Fifth, the local mode uses a 4-bit model and no reranker. We did not test that mode in the blind run.

### S25 · 55 s

- **On screen:** Slide 20 Lessons and future work (`20_lessons_future.png`)
- **Delivery:** Two halves: **learned** and **future**. Pause 1 s between them. DeepSeek: *deep seek*.

What did we learn? The planner and the automatic tier are the clear win. Simple flags from the model, plus a simple rule in code, work well. A judge needs clear rules. A strict judge with wrong reasons can hurt good answers. And a rewrite can add new errors, like a fake citation. So always measure, with a grader from another model family. For future work, we will finish the blind re-run of the fixed judge. We plan a judge from another model family, such as DeepSeek. We will not raise the tier when the student only asks for the full code again. And we will check the submission rules with a fixed list, not with the model.

### S26 · 20 s

- **On screen:** Slide 21 Thank you (`21_thanks.png`)
- **Delivery:** Slow down. Smile on **Thank you**. If the team prefers, all four can say *Thank you* together at the end.

To sum up. Our AI TA guides students one hint at a time. It moves up a tier on its own when a student is stuck. It checks every reply, with code and with a judge, and it shows every check. Thank you for listening.
