# 吳艾真 (Ai-Zhen): your lines

**Role:** Team lead. Testing on other PCs and in other languages. eeClass submission. Idea: plan the hints each turn.

**Your total speaking time:** 3:35 in 7 scenes (whole talk: 14:30).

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

### S01 · 15 s

- **On screen:** Slide 01 Title (`01_title.png`)
- **Delivery:** Smile, slow start. Stress **guides** and **does not give**. Pause 1 s at the end.

Hello everyone. Our project is an AI teaching assistant for AI CUP 2026. It helps students with solar panel defect detection. It guides them. It does not give them the answer.

### S02 · 40 s

- **On screen:** Slide 02 Team and roles (`02_team.png`)
- **Delivery:** Point to each name card as you say it. Ollama: *oh-LAH-mah*.

We are a team of four. I am Ai-Zhen, the team lead. I tested the system on other computers and in other languages. Nguyen Truong Phuc built the base AI TA: the planner, the judge and the web UI. He also ran the Kaggle evaluation. Quan made the local mode with Ollama, the info bar and the blocked-draft log. He tested it on a real GPU. You-Xuan wrote the README and the system notes. She polished the UI and edited this video. Each of us presents our own part.

### S03 · 35 s

- **On screen:** Slide 03 Goal (`03_goal.png`)
- **Delivery:** Count the four rules on your fingers. Pause after **not do the work for them**.

First, the goal. In AI CUP 2026, students find hotspots and cracks in solar panel images. They also write a short reason for each defect. Our TA should help them learn, not do the work for them. So it asks for the student's own idea first. It gives one hint at a time, in three tiers. It uses the official AI CUP documents as its source. And it checks every reply before the student sees it.

### S04 · 35 s

- **On screen:** Slide 04 Base choice (`04_base.png`)
- **Delivery:** Stress the three numbers: **one-seventy-one**, one-forty-one, one-thirty-five. Turn to Nguyen Truong Phuc at the end.

In Stage 1, each of us built an AI TA. We had to pick one as our base. We picked Nguyen Truong Phuc's TA. On the Stage 1 benchmark it scored 171 out of 200. GPT-6 scored 141 and Sonnet 5.5 scored 135, on the same ten questions. It already had the planner and the judge in code, 146 tests, and a log that shows any change. Now Nguyen Truong Phuc will explain how it works.

### S19 · 40 s

- **On screen:** Slide 17 Testing on other PCs and languages (`17_testing.png`)
- **Comes after:** Nguyen Truong Phuc (S18)
- **Delivery:** Replace the two [brackets] with your real setup and result. Stress **two things**.

Thank you, Phuc. My part was testing on other computers and in other languages. I installed the system on [PC: GPU and OS]. [RESULT: it ran end to end, or the problem you found]. I asked questions in English, Vietnamese and Traditional Chinese. I checked two things. Does the answer stay in my language? And is there any Simplified Chinese in the Chinese answers? My idea was to plan the hints each turn. Nguyen Truong Phuc's planner already does this, with a turn plan.

### S20 · 20 s

- **On screen:** Demo clip **C4** (fact question, English)
- **Delivery:** Stress **Facts are not solutions**.

This is a fact question: which labels are allowed in the submission file? Facts are not solutions. So the TA answers in full at tier 1, and it cites the official source.

### S21 · 30 s

- **On screen:** Demo clip **C5** (Vietnamese, then Traditional Chinese)
- **Delivery:** Replace the last bracket, or delete it. Then hand over to You-Xuan.

Now in Vietnamese. I ask which language the reason field should use. The TA answers in Vietnamese. Then I switch the interface to Traditional Chinese and ask how the final score is computed. The answer is in Traditional Chinese, with no Simplified characters. [RESULT: one sentence from your own tests].
