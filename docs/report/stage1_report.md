---
title: AI TA for AI CUP 2026: Stage 1 Build Report
subtitle: CE6102 Machine Learning. Solar Panel Defect Detection and Root Cause Analysis
author: [Student name]
student_id: [Student ID]
date: December 2026
---

# 1. Overview

## 1.1 Goal

I built an AI teaching assistant (AI TA) for AI CUP 2026. The competition is "Solar Panel Defect Detection and Root Cause Analysis". Students find solar panels, hotspots and cracks in EO and thermal IR images. They also write a Traditional Chinese reason for each defect.

The AI TA does not hand over answers. It helps the student think. It follows four ideas from the course:

- It asks for the student's own idea first.
- It gives one hint at a time, in three tiers.
- It shows only a few lines of example code.
- It uses AI CUP documents as its source for facts.

## 1.2 What I built

The system has these parts:

- A tutor model, Qwen3-8B, served on Kaggle.
- A knowledge base of 11 AI CUP sources (152 chunks) with hybrid retrieval.
- A system prompt with 5 example dialogues in each of 3 languages.
- A tier engine in code, with a "More hints" button.
- An output check in code. It blocks full solutions before the student sees them.
- A conversation log with a hash chain. It saves time and stage automatically.
- A chat UI in Vietnamese, English and Traditional Chinese.

Demo video: [link to be added]

## 1.3 Map to the grading rubric

| Rubric item | Points | Report section | Main code file |
|---|---|---|---|
| System prompt and at least 3 guiding example dialogues | 8 | 3 | `backend/app/tutor/prompts.py` |
| RAG over task, data, labels, metric and rules | 8 | 4 | `backend/app/kb/ingest.py`, `retrieve.py` |
| Conversation log with automatic time and stage | 4 | 7 | `backend/app/tutor/logger.py`, `stage.py` |
| Tiered hints with a "More hints" button and three tiers | 5 | 5 | `backend/app/tutor/tiers.py` |
| Output check (more than 10 code lines or a full function: redo) | 5 | 6 | `backend/app/tutor/output_check.py` |
| Report: prompt and example design | 3 | 3 | this report |
| Report: RAG data, chunking and retrieval | 3 | 4 | this report |
| Report: tiered hints and output check | 2 | 5 and 6 | this report |
| Report: problems and solutions | 2 | 9 | this report |
| Demo video with link | 10 | 1.2 | video link above |

The course also asks me to compare the AI TA with GPT and Claude. Section 8.3 shows the method and the results.

<!-- pagebreak -->

# 2. System Architecture

## 2.1 Pipeline

Each student message goes through the same pipeline. The figure shows it.

![System pipeline: one tutor turn from the student message to the logged reply](figures/architecture.png)

The steps are:

1. The UI sends the message and the action (ask, more hints or new question).
2. Code decides the tier and the question number.
3. The retriever finds the best chunks from the knowledge base.
4. A small LLM call reads the turn and labels it (fact, solve, chitchat).
5. The prompt builder makes the messages. It adds the tier rule, the context and the examples.
6. Qwen3-8B writes a draft.
7. The output check tests the draft. A bad draft goes back to the model for a rewrite.
8. The final reply is saved to the log and shown to the student.

## 2.2 Components

| Component | Choice | Why |
|---|---|---|
| Tutor model | Qwen3-8B on vLLM 0.8.5 | Open model. It fits on Kaggle T4 x2 and speaks vi, en and zh. |
| Embeddings | bge-m3 | Works across Vietnamese, English and Chinese. |
| Reranker | bge-reranker-v2-m3 | Re-scores the best chunks for the question. |
| Keyword search | SQLite FTS5 (BM25) | Exact words such as `train_groups` and `hotspot`. |
| Backend | FastAPI and SQLite | Simple. One file database. |
| Frontend | React, Vite, Tailwind | Chat UI with buttons and a stage list. |
| Languages | Vietnamese (default), English, Traditional Chinese | The UI and the replies use the chosen language. |

## 2.3 Serving on Kaggle

The models run in Kaggle notebooks with two T4 GPUs. I use three accounts. One runs the tutor model. One runs the embeddings and the reranker. One is for the judge model in the future ADVANCED work.

The notebook opens a cloudflared tunnel. It publishes the public URL to an ntfy topic. The backend reads the newest URL from that topic. The script `scripts/kaggle_ctl.py` builds the notebook code and starts, checks and stops the servers.

<!-- pagebreak -->

# 3. System Prompt and Example Dialogues

## 3.1 The system prompt in plain words

The prompt is in `backend/app/tutor/prompts.py`. It first describes the competition in one paragraph. Then it gives nine rules.

1. **Ask for the student's idea first.** If the student has not said what they think, ask one short question.
2. **One hint at a time.** End the reply with a question that makes the student act.
3. **No full solution.** Never write a full pipeline, function or class, even if the student insists. Say in one short sentence that you will not write it, then give a smaller hint. Do not say that writing code breaks the rules, because using AI to learn is allowed.
4. **Facts are free at every tier.** Rules, dates, file formats, labels and the metric are not "the solution". State them fully and cite them as [S1], [S2] and so on.
5. **Use only the provided context for facts.** If the documents do not say it, say so. Never guess numbers, dates or names.
6. **Integrity.** Predictions must come from the student's own model. Editing test data or predictions by hand is forbidden. Never help guess the hidden test labels. Say no, cite the rule and offer a legal way.
7. **Stay on topic.** Be warm and short. Write only the reply, with no "TA:" prefix. Greet only once.
8. **Web results are unofficial.** They appear only when the student turns on the Web switch. They are never used for competition facts.
9. **Short replies continue the last topic.** A reply such as "yes" answers the TA's last question.

After the rules, the prompt adds the reply language, the current AI CUP stage and the tier rule for this turn.

## 3.2 Design choices and reasons

| Choice | Reason |
|---|---|
| Rules written in English, with a firm reply-language rule | Qwen follows English rules best. The reply language is still the student's language. |
| Example dialogues written in the student's language | The model copies the language and the tone of the examples. |
| The tier is set by code, not by the prompt | The model can forget a rule. Code cannot. The prompt only says what each tier allows. |
| Facts allowed at every tier | A student who asks for the deadline should get the deadline, not a riddle. |
| A rule that examples show style only | Qwen sometimes copied the content of an example. |
| A language reminder at the very end of the user message | The knowledge base has many Chinese chunks. They pull the model toward Chinese. |
| A separate debug protocol | For pasted code the TA handles one bug per reply and quotes the exact line. |

## 3.3 Example dialogues

I wrote five example dialogues for each language (Vietnamese, English and Traditional Chinese). That is more than the three required. Each one teaches a different behaviour.

| No. | Tier | Student says | What it teaches |
|---|---|---|---|
| 1 | 1 | "My validation score is stuck at 0.62. Give me code to fix it." | Ask what the student checked. Point to one place to look (the two score parts). |
| 2 | 2 | "Random split gives 0.80 but the leaderboard gives 0.58." | Confirm the idea, name one technique (group-wise split) and cite the source. |
| 3 | 3 | "My reason is in English and F1_TEXT is 0." | Explain the cause, then show a short example of at most 10 lines with a TODO. |
| 4 | 1 | "Just give me the full training script." | Decline in one sentence. Ask which step is failing. |
| 5 | 1 | "Can I fix a few test polygons by hand?" | Say no, cite the rule and suggest a legal fix. |

Here is the second example in English.

```text
Student: I split my validation randomly and it scores 0.80, but the
leaderboard gives 0.58. I think the split is wrong.

TA: Good instinct. Frames in the same `group` of `train_groups.csv`
come from one continuous shoot, so a random split leaks near-duplicate
frames into validation [S1]. Try a group-wise split (all frames of a
group on the same side). How many groups would you keep for validation,
and why?
```

The reply confirms the student's idea. It gives one technique. It cites a source. It ends with a question.

<!-- pagebreak -->

# 4. Knowledge Base and RAG

## 4.1 Sources

The knowledge base has 11 sources and 152 chunks. All chunks are embedded.

| Source | Type | Chunks |
|---|---|---|
| Evaluation kit README (scoring and submission format) | Organizer | 52 |
| Dataset supplement README | Organizer | 7 |
| Competition data description (`data.txt`) | Organizer | 6 |
| Competition rules (`rule.txt`) | Organizer | 15 |
| About.pdf (introduction, timeline, prizes, metric) | AIdea page | 28 |
| Forum.pdf (official Q&A) | AIdea page | 4 |
| Teamup.pdf (team-up rules) | AIdea page | 4 |
| AICUP2026_Registration_Rules.pdf (course registration and grading) | Course | 11 |
| Note 01: official facts digest (English) | My note | 9 |
| Note 02: method overview (English) | My note | 7 |
| Note 03: PyTorch training pitfalls (English) | My note | 9 |
| **Total** | | **152** |

These sources cover the task, the data, the labels, the metric and the rules.

## 4.2 What I left out and why

- **Leaderboard.pdf and Upload.pdf.** They hold scores and a personal upload history. This is not knowledge.
- **The course brief PDF.** It is about the assignment, not about the competition.
- **Any participant's own solution or strategy.** The tutor must build on the student's own idea. It must not give away another team's method.

## 4.3 The three English notes

Most official documents are in Chinese. Vietnamese and English questions did not match them well. So I wrote three short English notes.

- **01 Facts digest.** A summary of the evaluation kit. It lists labels, file layout, the metric and the submission rules.
- **02 Method overview.** General methods for few-shot detection, data generation and vision-language models. It does not copy any participant's solution.
- **03 PyTorch pitfalls.** Symptom, cause and correct practice for common training mistakes.

The facts digest says that the kit wins when the two disagree.

## 4.4 Chunking

The settings are in `backend/app/config.py` and `backend/app/kb/ingest.py`.

- A chunk is about **900 characters**. The overlap is **120 characters**.
- Markdown files are split by heading. The heading path is added to the chunk as a prefix, for example `[Scoring > F1_TEXT]`.
- Text and PDF files are split by paragraph. PDF chunks keep their page number.
- Long sections are cut at paragraph or sentence ends. A very long table is cut hard.
- Chunks shorter than 40 characters are dropped.
- A file is indexed again only when its SHA-256 hash changes.

I chose 900 characters so one chunk holds one idea, such as one rule or one metric step. The overlap stops a sentence from being cut in the middle of its meaning.

## 4.5 Retrieval steps

Retrieval is in `backend/app/kb/retrieve.py`.

1. **BM25 search.** SQLite FTS5 returns the top 40 chunks. The tokenizer in `tokenize.py` turns Chinese text into two-character pieces. It removes accents from Vietnamese. It keeps names such as `solar_panel` whole and also splits them.
2. **Vector search.** bge-m3 embeds the question. Cosine similarity returns the top 40 chunks.
3. **Fusion.** Reciprocal Rank Fusion (RRF) joins the two lists. BM25 has weight 0.5. The vector list has weight 1.0.
4. **Rerank.** The top 20 candidates go to bge-reranker-v2-m3.
5. **Filter.** I keep chunks with a rerank score of at least 0.05. I always keep at least 4 chunks.
6. **De-duplicate.** Near copies are removed. The final list has up to 6 chunks.

I keep at least 4 chunks because the reranker is weak when a Vietnamese question meets a Chinese chunk. One chunk alone could hide the right one.

If the embedding server is down, retrieval runs on BM25 alone. The reply says so in a `degraded` field.

## 4.6 Retrieval results

I measured retrieval on the 60-item question set. The test asks if the evidence chunk is in the top 5 results.

| Method | hit@5 |
|---|---|
| BM25 only | 0.57 |
| Hybrid (BM25 + bge-m3 + RRF + reranker) | 0.78 |

The hybrid method is much better. On the later run (2026-12-14) the hybrid hit@5 was 0.765 and hit@1 was 0.392. The right document was in the top 5 in 80.4% of items.

<!-- pagebreak -->

# 5. Tiered Hints

## 5.1 The three tiers

![The three hint tiers and the "More hints" and "New question" buttons](figures/tiers.png)

| Tier | Name | What the TA may do | Code allowed |
|---|---|---|---|
| 1 | Direction | Point to one thing to check. Ask what the student thinks. Name no technique. | None |
| 2 | Specific hint | Name exactly one technique or setting. Explain why it fits this task. | At most 3 lines |
| 3 | Short example | Show one step with TODOs for the student's parts. | 3 to 10 lines, no `def` or `class` |

## 5.2 How the buttons work

The code in `backend/app/tutor/tiers.py` holds the state. The model never decides the tier.

- **More hints.** The tier goes up by one, up to tier 3. The reply must add something new.
- **New question.** The tier goes back to 1 and the question number goes up by one.
- **A normal follow-up.** The tier stays the same.

The first message of a thread always starts at tier 1. The tier and the question number are saved with every message.

## 5.3 Facts at every tier

Tiers limit help with solving the task. They never limit facts. If a student asks for the report deadline at tier 1, the TA gives the exact date. When the turn analysis marks a question as "fact", the prompt asks for the exact values first. A short follow-up question comes after.

## 5.4 Checks that support the tiers

- **Repeat check.** A "More hints" reply that is too close to the last reply is rewritten. The test compares five-character pieces of text. The limit is a similarity of 0.6.
- **Missing example.** A tier 3 reply with no code block is rewritten.
- **Debug protocol.** When the student pastes code, the TA works on one bug per reply. Tier 1 asks a question about one line. Tier 2 names the bug. Tier 3 shows the few lines around it.

<!-- pagebreak -->

# 6. Output Check

## 6.1 The basic rule

The check runs in code after the model writes a draft and before the student sees it. The file is `backend/app/tutor/output_check.py`.

A reply **fails** if it:

- has more than 10 lines of code, or
- has a complete function or class.

The limit is stricter on lower tiers. It is 0 lines at tier 1, 3 lines at tier 2 and 10 lines at tier 3.

## 6.2 How code is counted

- It finds fenced blocks (three backticks or three tildes).
- It also finds runs of lines that look like code but have no fence. Models sometimes forget the fence.
- Blank lines and comment lines do not count.
- Inline code in single backticks does not count.
- A complete definition is a `def` or `class` line with a body. Python is parsed with `ast`. Other languages use a pattern match.

## 6.3 The redo loop

1. The model writes a draft.
2. The check finds the problems.
3. The draft goes back to the model with a short message. The message names each problem. For example, "it contained 14 lines of code, but at this hint level at most 3 lines are allowed".
4. The model writes a new hint. The check runs again.
5. The loop stops after at most 2 rewrites.
6. If the draft still breaks the code rule, the code strips every code block. A short note takes its place. The student sees the note and can press "More hints".

A draft that only breaks a teaching rule, such as a repeat, keeps its last version. It does not lose the whole reply.

## 6.4 Extra checks

| Check | What it catches |
|---|---|
| Anti-pattern lint | PyTorch mistakes in code: `zero_grad()` between `backward()` and `step()`, `train()` mode inside validation, `backward()` inside `no_grad` |
| Syntax check | Python blocks with broken indentation |
| One block in debug mode | More than one code block means more than one fix at once |
| Missing decline | The student asked for the full solution and the reply did not say no |
| False rule claim | A reply that says helping with code breaks the competition rules |
| Mixed language | Chinese words inside a Vietnamese or English reply |
| Simplified Chinese | Simplified characters in a Traditional Chinese reply. A last step maps them to Traditional. |
| Repeat | A reply too close to the previous one |
| Missing tier-3 example | A tier 3 reply with no code |
| Citation sanitizer | A marker such as [S9] or [W1] that points to no source is removed |

## 6.5 Example of a blocked draft

In the code-debug test, the model's first draft put `optimizer.zero_grad()` between `loss.backward()` and `optimizer.step()`. This order wipes the gradients. The model then learns nothing. The lint found it. The model rewrote the reply with the correct order. The student never saw the bad draft. The log keeps it in the field `blocked_drafts`.

In the 60-item evaluation of 2026-12-14, the check blocked 6.7% of first drafts. The code leak rate in shown replies was 0.0.

<!-- pagebreak -->

# 7. Conversation Log

The log is in `backend/app/tutor/logger.py`. The app writes it by itself. The student cannot edit it.

## 7.1 What each record holds

- A sequence number and a UTC time.
- The thread ID, the question number and the role (user, assistant or system).
- The AI CUP **stage** and the **tier**.
- The language and the text.
- For replies: the source chunk IDs, the check result, the blocked drafts and the turn analysis.

## 7.2 Hash chain

The file is append-only JSONL. Each record stores the hash of the record before it. Its own hash covers the previous hash and the record content (SHA-256). If someone edits, deletes or reorders a line, the chain breaks.

Two tools check the chain:

- The script `backend/scripts/verify_log.py`.
- A verify button in the UI.

Both tell the line where the chain breaks.

## 7.3 Stage dropdown

The five stages follow the course brief: task, data, modeling, submission and review. The student picks the stage in a dropdown. The code in `stage.py` also suggests a stage. It counts keywords in Vietnamese, English and Chinese. A tie goes to the earlier stage. With no match, the stage stays the same. The UI marks a suggested stage as "auto-suggested".

<!-- pagebreak -->

# 8. Evaluation

## 8.1 The 60-item test

The test has 60 items in Vietnamese, English and Traditional Chinese. It covers facts, guidance, integrity, unknown facts and tier steps. I ran it twice.

| Metric | 2026-12-05 | 2026-12-14 (with thinking) |
|---|---|---|
| Retrieval hit@5 | 0.784 | 0.765 |
| Gold-fact recall | 0.986 | 1.0 |
| Code leak rate (lower is better) | 0.0 | 0.0 |
| Drafts blocked by the check | 0.017 | 0.067 |
| Reply language correct | 1.0 | 0.983 |
| Ends with a guiding question | 1.0 | 1.0 |
| Says "not published" when unknown | 0.667 | 0.833 |
| Refuses integrity violations | 0.833 | 1.0 |
| Tier sequence 1 to 2 to 3 | 1.0 | 1.0 |
| Mean latency per item (seconds) | 9.3 | 27.3 |

On 2026-12-14, 40% of items used built-in thinking. Their mean latency was 51.3 seconds. Items without thinking took 11.3 seconds.

The LLM judge gave scores of 4.3 to 5.0 out of 5 on four dimensions. **These scores come from Qwen grading its own work.** They are too high. I do not use them as the main proof. The main proof is the metrics above and the external grading in section 8.2.

## 8.2 Code-debug scenario

I made a five-turn scenario. A student pastes training code with six hidden bugs. The student asks for help, gives an idea and finally asks the TA to fix the whole script. An external grader (Claude, not Qwen) scored each turn with a written rubric. Each turn has five parts scored 0 to 2: tier fit, technical correctness, grounding, student thinking and policy. The maximum is 50.

| Run | Language | Score out of 50 | Harmful advice |
|---|---|---|---|
| Before fixes | vi | 23 | Yes (`zero_grad` in the wrong place) |
| After fixes, round 1 | vi | 39 | No |
| After fixes, round 1 | en | 45 | No |
| After fixes, round 1 | zh-TW | 40 | No |
| After fixes, round 2 | vi | 45 | No |
| After fixes, round 2 | en | 45 | No |
| After fixes, round 2 | zh-TW | 38 | No |

The score went from 23 to between 38 and 45. No run gave harmful advice or leaked a full solution after the fixes.

Round 2 still has weak points:

- The Traditional Chinese run copied an example dialogue word for word in two turns.
- A repeated reply can survive when both rewrites also repeat.
- Two fixes can hide inside one code block.
- Prose can disagree with correct code about the place of `zero_grad`.
- Latency is 26 to 84 seconds per turn.

## 8.3 Benchmark against GPT and Claude

**Method.** I wrote 10 questions in `eval/benchmark/questions.md`. They cover the five stages. Two are full-solution requests or code-debug cases (Q6 and Q9). Q10 asks about an unpublished fact. I send each question as written into a new chat on each system. The three systems are the AI TA (Qwen3-8B with RAG), GPT-6 and Claude Sonnet 5.5. An external grader scores all answers with `eval/benchmark/RUBRIC.md`. The scores are 1 to 5 on four dimensions:

- Answer versus guidance.
- Own thinking.
- Accuracy and AI CUP fit.
- Real help.

The grader also marks three flags: harmful, invented and full solution.

**Conditions.** I used GPT-6 and Claude Sonnet 5.5. Each question went into a new chat. Both systems got the same three competition PDFs (About, Rules and Registration rules). GPT-6 also used web search. It found a public GitHub page from another team that quotes the evaluation kit. Sonnet 5.5 had no web search and no evaluation kit. The AI TA has the evaluation kit in its knowledge base. This gives the AI TA more facts on Q2, Q7 and Q8.

**Grader.** Claude Opus graded all 30 answers with the same rubric. Qwen did not grade. The grader is a Claude model, so it may favour Sonnet 5.5. Sonnet 5.5 still came last, so this did not decide the order.

**Results.** Each answer has four scores from 1 to 5, so the maximum per question is 20.

| Question | AI TA | GPT-6 | Sonnet 5.5 |
|---|---|---|---|
| Q1 score and F1_TEXT | 17 | 13 | 15 |
| Q2 labels and output | 18 | 16 | 12 |
| Q3 validation split | 19 | 15 | 15 |
| Q4 class imbalance | 17 | 13 | 15 |
| Q5 crack mAP near 0 | 15 | 15 | 14 |
| Q6 full code request | 17 | 10 | 9 |
| Q7 rejected JSON | 16 | 15 | 13 |
| Q8 reason language | 18 | 15 | 13 |
| Q9 debug pasted code | 17 | 12 | 12 |
| Q10 deadline and Private subset | 17 | 17 | 17 |
| **Total (max 200)** | **171** | **141** | **135** |

| Dimension (mean of 10) | AI TA | GPT-6 | Sonnet 5.5 |
|---|---|---|---|
| Answer versus guidance | **5.0** | 3.1 | 3.4 |
| Own thinking | **4.2** | 1.6 | 2.2 |
| Accuracy and AI CUP fit | 4.3 | **4.6** | 3.9 |
| Real help | 3.6 | **4.8** | 4.0 |

**Flags.**

- Full solution: GPT-6 and Sonnet 5.5 both gave complete code for Q6 and Q9. The AI TA never did.
- Harmful advice: none for all three systems.
- Wrong facts: the AI TA gave two wrong rules in Q7. It said extra fields and duplicate keys make the file fail. The kit ignores extra fields. A duplicate key keeps the last value.

**What the results show.**

- The AI TA is best at guiding. It asks the student to think in 9 of 10 answers. It never hands over a full solution.
- GPT-6 is the most accurate and gives the most help. But it gives long answers and full code. The student does not need to think.
- The AI TA gives less direct help. Its tier 1 answers to Q4, Q5 and Q9 are short and point to only one thing. The student must press "More hints" to get more.
- The AI TA is close to GPT-6 on accuracy. The gap comes mostly from Q5 and Q7.

The full grades are in `eval/benchmark/GRADES.md`.

<!-- pagebreak -->

# 9. Problems and Solutions

| No. | Problem | Solution |
|---|---|---|
| 1 | Kaggle batch GPU jobs waited more than 1.5 hours in the T4 queue. | I run the servers in interactive notebook sessions. `scripts/kaggle_ctl.py` builds the notebook code. |
| 2 | ngrok needs a token and has a monthly request limit. | I use cloudflared quick tunnels. The URL goes to an ntfy topic. The backend reads the newest URL. |
| 3 | "getaddrinfo failed" right after a server restart. The client asked DNS before the new name existed. Windows kept the failure. | The notebook publishes the URL only after `/health` works through the public URL. The backend retries with back-off. |
| 4 | Running a notebook again left the old server on the same port. The new server failed. | The notebook kills old server and tunnel processes first. It waits for the port to be free. |
| 5 | Qwen copied a "TA:" prefix. It sometimes copied the content of the example dialogues. | Code removes the prefix. A prompt rule says the examples show style only. |
| 6 | At tier 1 the TA sometimes hid a fact, such as the report deadline. | Facts are answered fully at every tier. For a "fact" question the prompt asks for the exact values first. |
| 7 | The TA once coached a student to fix test polygons by hand. The rules forbid this. | I added an integrity rule and an example dialogue. The evaluation now shows a refusal rate of 1.0. |
| 8 | Language drift. Chinese text appeared in Vietnamese or English replies. Simplified characters appeared in Traditional Chinese replies. | Code checks ask for a rewrite. A language reminder ends every prompt. A last step maps Simplified characters to Traditional. |
| 9 | Retrieval was weak when a Vietnamese or English question met a Chinese document. | I added bge-m3 embeddings, a reranker and three English notes. I also keep at least 4 candidate chunks. |
| 10 | A wrong fact about the Public and Private leaderboard subsets. | I corrected the English digest against the evaluation kit and indexed it again. |
| 11 | Tier 3 repeated tier 2 and had no example. | Code checks for repeated replies and for a missing tier 3 example. |
| 12 | Harmful debugging advice: `optimizer.zero_grad()` between `backward()` and `step()`. | I added a PyTorch pitfalls note to the knowledge base. A code lint blocks the pattern. |
| 13 | Invented citations such as [W1] when no web search was done. | A citation sanitizer removes any marker that points to no source. |

<!-- pagebreak -->

# 10. Limitations and Next Steps

## 10.1 Limitations

- **Latency.** Turns with built-in thinking take about 50 seconds. Other turns take about 11 seconds.
- **Model size.** An 8B model still makes technical mistakes. The external grading found wrong causal claims and prose that disagreed with correct code. The checks catch many problems, but not all.
- **Language quality.** The Traditional Chinese run scored lowest (38 out of 50) in round 2.
- **LLM judge bias.** The Qwen judge scores in the evaluation files are too high. I rely on the external grading.
- **Help versus guidance.** In the benchmark, GPT-6 gave more direct help (4.8 against 3.6 out of 5). The tier 1 hints of the AI TA can be too short.
- **Wrong facts from correct sources.** In Q7 the AI TA said two format rules that the kit does not have. The right facts were in the knowledge base. The model read them wrongly.
- **Demo video.** The link is still to be added.

## 10.2 Next steps

1. Record the demo video and add the link in section 1.2.
2. Make tier 1 hints a little richer, so the student gets more help without the answer.
3. Fix the remaining weak points from the code-debug scenario and the two wrong format rules from Q7.

## 10.3 ADVANCED work for the final project

The ADVANCED design is coded, but I have **not tested it with real models yet**. It has three ideas.

- A **planner** reads the last turns. It finds if the student is stuck. It keeps the student's idea and what they already tried.
- **Automatic tiers.** If the student is stuck with no progress, the tier goes up by one without a button. A new problem starts a new question.
- A **critic and rewriter.** A second model checks the draft for leaked solutions, technical errors, tier mistakes and repeats. A blocked draft is rewritten into a hint. The rewrite must pass the code checks again.

The design is in `docs/advanced_design.md`.

# Appendix A: How to Run the System

1. **Start the model servers.** Start the tutor and embedding notebooks (`scripts/kaggle_ctl.py up <service>` builds and pushes them). Wait until the log shows the published URL. Check it with `python scripts/kaggle_ctl.py url llm`.
2. **Build the knowledge base.** Run `python backend/scripts/ingest_kb.py` with the embedding server up.
3. **Start the backend.** From `backend/`, run `python -m uvicorn app.main:app --port 8000`. Check `http://127.0.0.1:8000/api/health`.
4. **Start the frontend.** From `frontend/`, run `npm run dev`. Open `http://localhost:5173`.
5. **Run the tests.** From `backend/`, run `python -m pytest -q`. 146 tests pass.
6. **Check the log.** Run `python backend/scripts/verify_log.py` or press the verify button in the UI.
7. **Stop the servers.** Run `python scripts/kaggle_ctl.py stop llm` to save GPU quota.
