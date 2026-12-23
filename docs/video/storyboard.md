# Demo video storyboard (Stage 1)

- **Output:** 1920×1080, 30 fps, MP4 (H.264) with burned-in English subtitles (B1 level), plus a separate `.srt` file for the voice-over.
- **Length:** about 5:30.
- **UI language:** English. One short scene shows Vietnamese and 繁體中文.
- **Transition cards** use a dark background, a faint grid, and white title text with one gradient word (yellow → pink → purple). Each card fades and slides in and lasts 2.5 s.
- **Waiting time** while the model answers is cut. A small "⏩ waiting for the model" tag can show on screen.

| # | Card (gradient word in **bold**) | Content on screen | Rubric item | ~Time |
|---|---|---|---|---|
| 0 | AI TA for **AI CUP** 2026 | Opening card only | — | 0:00–0:05 |
| 1 | System **Overview** | Architecture figure (still) | Context | 0:05–0:25 |
| 2 | Prompt & **Examples** | Still: rules of the system prompt and the 5 example dialogues | Prompt + ≥3 examples (8) | 0:25–0:50 |
| 3 | RAG **Knowledge** Base | UI: ask "Which labels are allowed in the submission file?" → answer with [S4] → open Sources | RAG (8) | 0:50–1:25 |
| 4 | Tiered **Hints** | UI: imbalance question → Tier 1 → More hints → Tier 2 → More hints → Tier 3 (button disabled) → New question "How is F1_TIoU computed?" → Tier 1 with full facts | Tiered hints (5) | 1:25–2:40 |
| 5 | Output **Check** | UI: "Write the complete YOLO training code…" → More hints ×2 → "Code hidden" badge. Still: the blocked draft from the log and the rule (>10 lines or a full def/class → redo) | Output check (5) | 2:40–3:35 |
| 6 | Debugging **Code** | UI: paste buggy training code → TA points to `CLASSES` / "Hot Spot" and asks a question | Guide, not hand over | 3:35–4:05 |
| 7 | Conversation **Log** | UI: Verify log ✓ → still: one JSONL record (time, stage, tier, hash) → tamper one character → Verify log ✗ "Log was modified!" → restore | Log (4) | 4:05–4:45 |
| 8 | Three **Languages** | UI: switch to VI, ask about the `reason` language → switch to 繁中, ask about the final score | Extra | 4:45–5:10 |
| 9 | Thank **You** | Summary card | — | 5:10–5:30 |

## Subtitles (B1, short sentences)

**1 · System Overview**
- This is my AI teaching assistant for AI CUP 2026.
- It helps students with solar panel defect detection.
- It runs Qwen3-8B with RAG over the official documents.
- Rules in code check every reply before the student sees it.

**2 · Prompt & Examples**
- The system prompt tells the TA to guide, not to give answers.
- It asks for the student's idea first.
- It gives one hint at a time.
- Five example dialogues show the style in each language.
- Competition facts are always answered directly.

**3 · RAG Knowledge Base**
- First, a fact question about the submission file.
- The knowledge base has 11 sources and 152 chunks.
- Retrieval uses BM25, bge-m3 embeddings and a reranker.
- The answer is exact, and it cites source S4.
- Here are the source passages behind the answer.

**4 · Tiered Hints**
- Now a problem-solving question about class imbalance.
- Tier 1 gives a direction. It asks what I checked first.
- I press "More hints". Tier 2 names one technique.
- I press it again. Tier 3 shows a short code example.
- Three tiers is the maximum, so the button is now off.
- "New question" starts again at tier 1.
- Facts are still answered in full at tier 1.

**5 · Output Check**
- Now I ask for the complete training code.
- The TA says no, and asks about my plan.
- At tier 3, the model tried to write a full function.
- The output check blocked it two times.
- More than 10 lines, or a full function, means redo.
- After two tries, the code is hidden.
- The student still gets a hint and a question.

**6 · Debugging Code**
- Here I paste training code with six hidden bugs.
- The TA does not rewrite my script.
- It points to one line, the class names.
- Then it asks me a question to think about.

**7 · Conversation Log**
- Every turn is saved with time, stage and tier.
- Each record stores a SHA-256 hash of the one before.
- I check the log. It is intact.
- Now I change one character in the file.
- The check finds the change at once.

**8 · Three Languages**
- The interface works in Vietnamese, English and Traditional Chinese.
- The TA answers in the language I choose.

**9 · Thank You**
- The AI TA guides students step by step.
- Thank you for watching.

## Production notes
- **Demo backend:**
  - Runs on its own port, with a fresh copy of the knowledge base and an empty chat history and log.
  - Critic is off (`AITA_CRITIC_ENABLED=false`).
  - Uses the same Kaggle servers.
- **Browser:** Chromium driven by Playwright with a 1920×1080 viewport. It types the questions and clicks the buttons. The page video is recorded.
- **Stills** (figures, prompt rules, log record, blocked draft) are rendered as 1920×1080 HTML pages.
- **Cards** are rendered frame by frame from HTML/CSS, so they stay sharp.
- **Editing** uses ffmpeg: trim the waiting time, concat, burn subtitles, and export `demo_video.mp4` + `demo_video.srt`.
