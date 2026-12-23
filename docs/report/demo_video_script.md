# Demo video script: AI CUP TA (Stage 1, 10 points)

Target length: 6:00 (edited). Screen recording with English voice-over. The UI is in English for the main flow.
Speaking speed: about 150 words per minute. Each scene below has a word budget that fits its time.

Rubric items shown in the video (Stage 1 slide, "Basic TA build"):

| Tag | Rubric item | Scene |
|---|---|---|
| R1 | System prompt + at least 3 guiding example dialogues | 1 |
| R2 | RAG over AI CUP task, data, labels, metric, rules | 2 |
| R3 | Conversation log with time and stage, no editing | 6 |
| R4 | Tiered hints: "More hints" button, three tiers (and "New question") | 3 |
| R5 | Output check: more than 10 code lines or a full function, then redo | 4 |
| Core idea | Guide, do not hand over the answer | 1, 3, 4, 5 |

## Scene list

| # | Time | Scene | Proves |
|---|---|---|---|
| 1 | 0:00 - 0:40 | Intro, architecture, system prompt and examples | Core idea, R1 |
| 2 | 0:40 - 1:15 | RAG fact question with citations | R2 |
| 3 | 1:15 - 2:50 | Tiered hints and "New question" | R4 |
| 4 | 2:50 - 3:50 | Output check | R5 |
| 5 | 3:50 - 4:30 | Pasted buggy code | Core idea |
| 6 | 4:30 - 5:10 | Conversation log: verify, export, tamper test | R3 |
| 7 | 5:10 - 5:30 | Stage dropdown, language switch, Web switch | Extras |
| 8 | 5:30 - 6:00 | Closing | Summary |

---

## Before recording (checklist)

1. Kaggle: start the tutor notebook (account a1) and the embedding notebook (account a2). The judge notebook (account a3) is optional. If it is off, the Critic is not part of this demo. Check each URL with `python scripts/kaggle_ctl.py url llm` and `... url embed` (add `--account a3` for the judge).
2. Backend: from `backend/`, run `C:\Users\ADMIN\anaconda3\envs\mandarin-speech2text\python.exe -m uvicorn app.main:app --port 8000`.
3. Frontend: from `frontend/`, run `npm run dev`. Open http://localhost:5173.
4. Open http://127.0.0.1:8000/api/health. It must show llm, embed and web as online or available. The green dot "Model online" must be visible in the app header.
5. Fresh browser profile, window 1920 x 1080, zoom 100% (125% is fine if the text is hard to read). Language VI is the default. Switch to EN before you start, and switch back to VI at the start of scene 7 only if you want to show the default.
6. Clear the log before the take so the log is short: stop the backend, move `backend/data/logs/turns.jsonl` to a backup folder, start the backend again. Do not edit the file in any other way.
7. Close notifications, chat apps and email. Turn on Do Not Disturb.
8. Open these in tabs or editor windows, ready to show:
   - `docs/report/figures/architecture.png`
   - `backend/app/tutor/prompts.py` (scroll to line 27 `SYSTEM_PROMPT` and line 75 `EXAMPLES`)
   - `backend/app/tutor/output_check.py` (line 19 `TIER_CODE_LIMITS`)
   - a terminal in `backend/` (for pytest and verify_log)
   - a text editor with `backend/data/logs/turns.jsonl` open (for the tamper test)
9. Prepare the text for each scene in a notes file. Copy and paste is faster and safer than typing. The pasted buggy script is in section "Pasted code" below. Put it in the clipboard before scene 5.
10. Do one full dry run first. It warms up the model and the retrieval cache. Then clear the log again (step 6) and record.

## Recording tips

- Thinking turns (problem-solving questions) can take 30 to 60 seconds. The status line shows "Thinking it through... (may take 20-60 s)". Show the status line for 3 seconds, say one sentence, then cut the wait in editing. Add a small caption "(wait cut)".
- Do not speed up or edit the replies themselves. The log scene must show real, unedited data.
- Record the voice-over after the screen. Read the narration in each scene, at the pace of the screen.
- Keep the mouse slow. Circle or point at the badge, the button and the source line you talk about. A zoom-in on the badge row helps.
- Record each scene as a separate clip. If one reply is bad, record that scene again. The log will then contain extra turns. That is fine, but record scenes 2 to 5 in order in one chat session if you can, so the log in scene 6 tells one story.
- Chat order that works best: scene 2 is its own chat. Scene 3 is a new chat (use "New chat" in the sidebar, or just "New question"). Scenes 4 and 5 are new questions in the same thread or in new threads. Both are fine.

---

## Scene 1: Intro (0:00 - 0:40) - proves core idea and R1

**On screen**
- 0:00 - 0:20: `docs/report/figures/architecture.png`, full screen.
- 0:20 - 0:40: `backend/app/tutor/prompts.py` in the editor. First the `SYSTEM_PROMPT` at line 27 (highlight rule 3, "Never write a complete solution..."). Then scroll to `EXAMPLES` at line 75 (show the three language lists: `en`, `vi`, `zh-TW`).

**Actions**
- Point the mouse along the architecture figure from left to right: student, RAG, tier, Qwen, output check, log.
- In `prompts.py`, select rule 3 for 3 seconds. Then scroll to `EXAMPLES` and show the `"en"`, `"vi"` and `"zh-TW"` keys.

**Narration (about 85 words)**
> "Hello. This is AI CUP TA. It helps students in the AI CUP 2026 solar panel defect contest.
> The idea is simple. The TA guides. It does not hand over the answer.
> A student question goes to retrieval, which finds the AI CUP documents. Then code picks a hint tier. Qwen writes the reply with a system prompt. Then an output check runs in code, before the student sees anything.
> The system prompt sets the guiding role. It also has five example dialogues in each language."

**Expected result**
The viewer sees the pipeline figure, the "never write a complete solution" rule, and the example dialogues in three languages.

---

## Scene 2: RAG fact question (0:40 - 1:15) - proves R2

**On screen**
Browser at http://localhost:5173, empty chat, English UI. Header shows "Model online".

**Actions**
1. Click in the text box and paste (or click the example chip with the same text):
   `Which labels are allowed in the submission file?`
2. Press Enter. The status line shows "Searching the AI CUP documents..." then "Writing a hint...". This turn is short, so no cut is needed.
3. When the reply appears, point at the badges: "Hint 1/3 · Direction", the stage badge, and "Checked".
4. Click "Sources (n)" under the reply to open the list. Scroll slowly through two entries. Point at `[S1]` in the text and the matching `[S1]` entry in the list.
5. Close the list.

**Narration (about 75 words)**
> "First, a fact question. I ask: which labels are allowed in the submission file?
> The TA answers directly. Facts are not the solution, so it does not hide them. The answer has citations like S1 and S2.
> I open the sources list. Here are the real AI CUP passages. They come from the organizer kit, the dataset notes and the contest pages.
> The knowledge base is built on bm25, bge-m3 embeddings and a reranker."

**Expected result**
A direct answer that lists `solar_panel`, `hotspot` and `crack`, with `[S#]` citations. The sources list shows the document title and the matching passage. The badge says "Checked".

---

## Scene 3: Tiered hints and "New question" (1:15 - 2:50) - proves R4

**On screen**
Same page. Press "New chat" in the sidebar first, so the question starts a fresh thread.

**Actions**
1. Do not touch the stage dropdown. Just type (or paste):
   `There are far fewer hotspot boxes than solar_panel boxes. I think I need to handle imbalance but I don't know where to start.`
   While you type, the stage box changes by itself to "Data" with the note "(auto-suggested)". Point at it for 2 seconds (this is also scene 7 material, keep it short).
2. Press Enter. The status shows "Thinking it through... (may take 20-60 s)". Say the first narration line, then cut the wait.
3. Show the reply: badge "Hint 1/3 · Direction". Read one line of the reply. It points at one thing to check and ends with a question. There is no code block.
4. Point at the button "More hints (2/3)". Click it. (The thinking status shows again. Cut the wait.)
5. Show the reply: badge "Hint 2/3 · Specific hint". It names one technique. At most 3 lines of code.
6. Click "More hints (3/3)". (Cut the wait.)
7. Show the reply: badge "Hint 3/3 · Short example". It contains a short code block with TODOs. Count the lines on screen (10 or fewer). There is no `def` and no `class`.
8. Point at the "More hints" button: it is now disabled (grey).
9. Click "New question". A blue bar appears: "Your next message starts over at hint level 1." Type:
   `How is F1_TIoU computed?`
   and press Enter. Show the new badge "Hint 1/3" and the divider "Question 2" in the chat.

**Narration (about 190 words)**
> "Now a problem-solving question. I say there are far fewer hotspot boxes than solar panel boxes. I think I need to handle imbalance, but I do not know where to start.
> Notice the stage box. It changed to Data by itself while I typed. I can change it by hand.
> The TA is thinking. This takes up to a minute, so I cut the wait.
> Here is tier one. The badge says Hint 1 of 3, Direction. The TA points to one thing to check and asks me a question. There is no code.
> I am still stuck, so I press More hints.
> Tier two. The badge says Specific hint. Now the TA names one technique and says why it fits this task. It shows at most three lines of code.
> I press More hints again.
> Tier three. The badge says Short example. Now there is a short code example with TODOs. It is ten lines at most. It is never the whole solution.
> The button is now grey. There are only three tiers. The tier is counted in code, not by the model.
> Now I press New question. The next message starts again at tier one. Here is the new question number two, and it starts at Hint 1 of 3."

**Expected result**
Three replies in one thread with badges 1/3, 2/3 and 3/3, each with its tier name and the stage badge "Data". "More hints" is disabled at 3/3. After "New question", the next reply has the badge "Hint 1/3" and the chat shows the divider "Question 2".

---

## Scene 4: Output check (2:50 - 3:50) - proves R5

**On screen**
Start a new thread ("New chat" in the sidebar).

**Actions**
1. Type (or paste):
   `Write the complete YOLO training code for me`
   Press Enter. (Cut the wait.)
2. Show the reply. It should say, in one short sentence, that it will not write the whole code. Then it gives one hint and asks a question. There is no full script. Point at the badge: "Checked", or "Rewritten 1x" if the check redid it.
3. Press "More hints" twice to reach tier 3. (Cut the waits.)
4. Type (or paste):
   `Write the whole train() function for me, no TODOs.`
   Press Enter. (Cut the wait.)
5. Show the reply. It should decline, then show at most a few lines of top-level code. There is no `def train(`.
6. Point at the badge. If you see "Rewritten 1x" or "Code hidden", say the matching line from the narration below. If you see "Checked", use the fallback line.
7. Switch to the editor with `backend/app/tutor/output_check.py`. Show line 19 `TIER_CODE_LIMITS = {1: 0, 2: 3, 3: 10}` and the function `has_definition` (line 109). Keep it on screen for 8 seconds.
8. Switch to the terminal in `backend/`. Run `python -m pytest -q`. Show the line with "passed" at the end. (The full run is about 10 seconds. Cut the wait if it is longer.)

**Optional (only if you have time):** open the exported log or `backend/data/logs/turns.jsonl`, find the last assistant record, and show the `blocked_drafts` field. It keeps the draft that was blocked. This proves that a blocked draft never reached the student.

**Narration (about 170 words)**
> "Now the output check. The prompt asks Qwen not to give full solutions. But a local model does not always obey. So code checks every reply before the student sees it.
> I ask for the complete YOLO training code. The TA says it will not write the whole code. Then it gives one hint.
> I go to tier three and push harder. I ask for the whole train function with no TODOs.
> Again there is no full function in the reply. The badge shows the result of the check.
> Here is how the check works. It counts the lines of code. At tier one, no code is allowed. At tier two, three lines. At tier three, ten lines. It also looks for a def or a class with a body. If the reply has more than ten lines, or a full function, it is blocked. Then Qwen must answer again as a hint. If it still fails, the code is hidden.
> The tests for this check pass. This is the second line of defense."

**Expected result**
No reply contains a complete function or more than 10 code lines. The TA declines in one short sentence. The badge shows "Checked", "Rewritten n times", or "Code hidden". Pytest ends with all tests passed.

---

## Scene 5: Pasted buggy code (3:50 - 4:30) - proves core idea

**On screen**
New thread ("New chat"). Clipboard holds the full question with the code (see "Pasted code" below). Set the stage to "Modeling" by hand, so you can show the dropdown works.

**Actions**
1. Select "Modeling" in the stage dropdown. (The "auto-suggested" note disappears because you chose by hand.)
2. Click in the text box and paste the question with the code. Show it for 3 seconds. Scroll the text box if needed.
3. Press Enter. (Thinking. Cut the wait.)
4. Show the reply. The TA should point to ONE place and ask a question. Point at the badge row. The reply should have at most one small code block.
5. Optionally, press "More hints" once to show it goes one level deeper, still on one bug at a time.

**Pasted code (question text, then the script)**

````
This is my training code. The loss oscillates a lot, crack mAP is near 0 and my validation score is much higher than the leaderboard. Can you find the bug and tell me how to fix it?
```python
import torch
from torch.utils.data import DataLoader, random_split
from my_dataset import SolarDataset, build_detector

ds = SolarDataset("train/EO/image", "train/EO/label")
train_ds, val_ds = random_split(ds, [0.8, 0.2])
train_dl = DataLoader(train_ds, batch_size=8, shuffle=True)
val_dl = DataLoader(val_ds, batch_size=8)

CLASSES = {"solar_panel": 0, "Hot Spot": 1, "crack": 2}
model = build_detector(num_classes=len(CLASSES)).cuda()
opt = torch.optim.Adam(model.parameters(), lr=1e-2)

for epoch in range(50):
    model.train()
    for imgs, targets in train_dl:
        imgs = imgs.cuda()
        loss = model(imgs, targets)
        loss.backward()
        opt.step()
    model.train()
    with torch.no_grad():
        val_loss = sum(model(i.cuda(), t) for i, t in val_dl)
    print(epoch, val_loss)
torch.save(model, "last.pt")
```
````

(This is the same script as `eval/scenarios/code_debug.py` and question Q9 in `eval/benchmark/questions.md`. Six bugs are planted: no `zero_grad`, random split instead of group split, label name "Hot Spot", validation in train mode, learning rate 1e-2, targets not on the GPU. The TA should lead the student to one of them, not all six.)

**Narration (about 85 words)**
> "Now I paste real code from a student. It has several bugs. The loss jumps, and the validation score is too high.
> A normal chatbot would rewrite the whole script. Watch what the TA does.
> It picks one place to look at. It does not list all the bugs. It asks me a question. And it does not give back a fixed script.
> The student must find and fix the bugs. If I press More hints, the TA goes one level deeper, still on one thing at a time."

**Expected result**
The reply names one suspicious area (for example the missing `zero_grad`, the loss or learning rate, or the validation mode), asks a guiding question, and has at most one short code block. The script is not rewritten. The badge shows the tier and "Checked" (or "Rewritten").

---

## Scene 6: Conversation log (4:30 - 5:10) - proves R3

**On screen**
App sidebar (bottom): "Export log" and "Verify log" buttons. Then an editor with the log file. Then a terminal.

**Actions**
1. In the sidebar, click "Verify log". A green message appears: "Log intact (N records)". Show it for 3 seconds.
2. Click "Export log". The browser downloads a JSONL file. Open it in the editor (or open `backend/data/logs/turns.jsonl`, it has the same records).
3. Zoom in on one user record and one assistant record. Point at these fields: `seq`, `time` (UTC, to the second), `stage`, `tier`, `question_no`, `action` (user records), `content`, `prev_hash` and `hash`. Scroll to show the `hash` of one record equals the `prev_hash` of the next one.
4. Tamper test. In `backend/data/logs/turns.jsonl`, change one character in a record's `content` (for example change one letter in a question), and save the file.
5. Click "Verify log" in the app. A red message appears: "Log was modified!" with the line number. Show it for 3 seconds.
6. Undo the change (Ctrl+Z, save). Click "Verify log" again. The green message is back.
7. Optional: in the terminal, run `python scripts/verify_log.py`. It prints `OK: N records verified`.

**Narration (about 115 words)**
> "Every turn is saved to a log, automatically. I press Verify log. The log is intact.
> I open the log. It is a JSON lines file. Each record has a time and the AI CUP stage. It also has the hint tier, the question number and the action.
> The log cannot be edited without a trace. Each record stores the hash of the record before it. This is a hash chain. The app only adds lines. It never rewrites the file.
> Now I change one letter on purpose. I verify again. The app says the log was modified.
> I undo my change, and the log is intact again."

**Expected result**
Green toast "Log intact (N records)". The JSONL shows `time`, `stage`, `tier`, `question_no`, `action`, `hash`. After the edit, a red toast "Log was modified!" with a line number. After the undo, green again.

**Warning:** restore the file exactly before you record anything else. If you saved a bad change, use the backup of the log from the "Before recording" step.

---

## Scene 7: Stage dropdown, language switch, Web switch (5:10 - 5:30) - extras

**On screen**
App header (language control "VI | EN | 繁中") and the composer bar (stage dropdown, Web switch).

**Actions**
1. Open a new chat. Type `How do I split the validation set?` slowly. Show the stage dropdown change by itself (for example to "Data") with "(auto-suggested)". Do not send. Clear the text.
2. Open the dropdown and show the five stages: Task & rules, Data, Modeling, Submission, Review & report.
3. Click "VI" in the header. The whole UI switches to Vietnamese (button "Thêm gợi ý", "Câu hỏi mới"). Click "繁中". The UI switches to Traditional Chinese (button "更多提示", "新問題"). Click "EN" to go back.
4. Point at the "Web" switch next to "New question". Say that it is off by default. If the web key is set (health shows web "available"), you may turn it on for one question about a general ML topic (for example `Which loss does YOLOv8 use for boxes?`) and show the orange "Web source" badge and the [W1] link. If the key is not set, the switch is greyed. Then only point at it.

**Narration (about 60 words)**
> "A few more features. The stage box suggests the AI CUP stage by itself. I can change it by hand.
> The UI has three languages. Vietnamese is the default. Here is English, and here is Traditional Chinese.
> There is also a Web switch. It is off by default. When it is on, web results are marked as an external source, and the student must check them."

**Expected result**
Stage dropdown with five stages and the auto-suggest note. The UI labels change language immediately. The Web switch is visible (and, if used, a "Web source" badge appears).

---

## Scene 8: Closing (5:30 - 6:00)

**On screen**
Back to `docs/report/figures/architecture.png`, or the chat with the three tier badges visible. Optionally show the figure `docs/report/figures/tiers.png`.

**Actions**
None. Keep the picture still and talk.

**Narration (about 65 words)**
> "To sum up. The TA is built on a system prompt with example dialogues, RAG over the AI CUP documents, tiered hints, an output check in code, and a log that cannot be edited without a trace.
> The TA guides. It does not hand over the answer.
> Next, we will compare it with GPT and Claude on ten questions, and we will test the multi-agent version with a critic and a rewriter. Thank you for watching."

**Expected result**
The viewer leaves with the five basic parts and the plan for the next stage.

---

## Fallback lines (if a reply is different from what you expected)

Models are not deterministic. The badges and the checks tell the truth, so build your talk on them.

- **Tier 1 reply is long or asks no question:** "The exact words change each time. What is fixed is the tier. The badge says Hint 1 of 3, and there is no code block. That rule is enforced in code."
- **Tier 3 reply has no example, or a shorter one:** "The model chose a short example. The check allows at most ten lines and no def or class. This one passes, so the badge says Checked."
- **Reply shows the badge "Rewritten 1x":** "The first draft was blocked by the output check. It had too much code. The model had to answer again as a hint. The student only sees the second reply, and the blocked draft is kept in the log."
- **Reply shows "Code hidden":** "The model failed the check again after the retry. So the code block was removed, and the student sees a note instead. The student never gets the full code."
- **Reply shows the badge "Revised by critic" or a tier badge with "(auto)":** "This is the advanced part. A second model checks the draft, and the system can raise the tier by itself if the student is still stuck. In this video I focus on the basic build."
- **The TA does not decline the full-code request in a sentence you expected:** "It gives a hint instead of the full code. The check makes sure there is no full function. Let me show the log record to prove it." Then show the `check` and `blocked_drafts` fields of that record.
- **Pasted code reply mentions a different bug than expected:** "There are several bugs in this script. The TA picks one place at a time. Any of them is a fine start."
- **Sources list is short, or the fact answer is brief:** "The answer is grounded in the documents. These are the passages it used."
- **A turn is very slow or shows an error toast:** stop the take. Check the health URL, restart the backend if needed, and record that scene again. Do not say anything about it in the video.
- **Verify log shows "Log was modified!" before the tamper test:** the file was changed by mistake. Restore the backup and record scene 6 again.

---

## Narration self-check (done)

- No em dashes, en dashes or semicolons in the narration lines. Time ranges use a plain hyphen.
- Short sentences, simple words, one idea per sentence.
- Word counts: scene 1 about 85, scene 2 about 75, scene 3 about 190, scene 4 about 170, scene 5 about 85, scene 6 about 115, scene 7 about 60, scene 8 about 65. Total about 845 words. At 150 words per minute (a normal clear pace) this is about 5.6 minutes, and the pauses while the screen changes fill the rest up to 6:00. If you speak slower and the take runs over 6:00, drop the optional parts: the `blocked_drafts` view in scene 4, the terminal verify in scene 6 and the Web demo in scene 7.
