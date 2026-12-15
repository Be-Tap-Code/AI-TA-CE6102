# Project status — CE6102 AI TA (updated 2026-12-15)

## 1. Done

### BASIC (Stage 1 rubric) — complete
- **Tutor:**
  - Qwen3-8B on Kaggle, with a system prompt and 5 example dialogues for each of vi, en and zh-TW.
  - Tiered hints, with the "More hints" and "New question" buttons.
- **Output check in code:**
  - Code limits per tier: tier 1 allows no code, tier 2 up to 3 lines, tier 3 up to 10 lines.
  - No complete def/class.
  - Lint for anti-patterns such as zero_grad.
  - Checks for language drift, Simplified characters in zh-TW, citation sanitising, duplicate replies, missing tier-3 examples, more than one fix per reply, a missing decline when asked for a full solution, and broken indentation.
- **RAG:**
  - 11 sources, 152 chunks: the organizer kit, the dataset README, the AIdea pages, and 3 English notes (facts digest, methods, PyTorch pitfalls).
  - BM25 + bge-m3 + RRF + reranker, keeping at least 4 sources.
- **Log:** append-only JSONL with a SHA-256 hash chain. It can be checked with `scripts/verify_log.py` or the UI button.
- **Extras:**
  - LLM turn analysis, built-in Qwen3 thinking for problem-solving turns, opt-in Tavily web search with [W#] links, and a debug protocol for pasted code.
  - A UI in 3 languages (VI by default).
  - 146 tests pass.

### ADVANCED (multi-agent) — code done, not yet tested with real models
- **Planner:**
  - Reads the recent turns and detects `stuck` or `progress`.
  - Tracks `student_idea`, `tried`, `next_step` and `avoid`.
  - Adds a per-turn **TURN PLAN** block to the prompt.
- **Automatic tiers:**
  - When the student is stuck without progress, the tier goes up by 1.
  - A different problem starts a new question.
  - The "(auto)" badge appears in the UI.
- **Critic (judge) + Rewriter:**
  - Checks for leaked solutions, technical errors, tier violations, ungrounded claims and repeats. The verdict is enforced in code.
  - The Rewriter turns a blocked draft into a hint. The rewrite must pass the code checks again.
  - Design: `docs/advanced_design.md`.

### Evaluation so far (external grading by Claude, not Qwen)
- **60-item eval:** fact recall 1.0, code leak 0, integrity 1.0. See `eval/reports/20261214-134456-merged`.
- **Code-debug scenario:** before 23/50; after round 2, vi 45, en 45, zh-TW 38. See `eval/scenarios/GRADES.md`.
- **Benchmark of 10 questions:** AI TA (BASIC) answers are in `eval/benchmark/answers.csv`.

## 2. Next steps (tomorrow)

1. **Start the judge on Kaggle account a3 (`ntphuc149`):**
   - Open a new notebook with GPU T4×2 and Internet on.
   - Paste all of `kaggle/.build/llm-a3/server.py`, then Run All.
   - Wait until the log shows `published https://…`, about 10–15 minutes.
   - Check with `python scripts/kaggle_ctl.py url llm --account a3`.
   - Accounts a1 (Qwen tutor) and a2 (embed) stay the same: run their usual notebooks.
2. **Test ADVANCED and measure judge bias (Qwen3-8B judge):**
   - Run the code-debug scenario in vi, en and zh-TW, plus a "still stuck" scenario for automatic tiers.
   - Claude grades the runs with the rubric.
   - Compute the critic's recall and false positives against Claude's grades.
3. **Switch the judge to DeepSeek-R1-Distill-Llama-8B** on a3. It is MIT-licensed, not gated, and a different model family. Code changes still to do:
   - Pass the model name to `llm.chat`.
   - Split on `</think>` only, because the opening `<think>` tag is in the prompt.
   - Give it its own thinking budget.
   - Put the critic's instructions in the user message, with temperature 0.6.
   - Move the Rewriter to Qwen #1, since DeepSeek is weaker in vi and zh-TW.
   - Then rerun the same evaluation and compare it with the Qwen judge.
4. **Benchmark vs GPT/Claude:**
   - Ask the 10 questions in `eval/benchmark/questions.md` in a NEW chat on each system.
   - Paste the answers into `eval/benchmark/answers.csv` (columns `answer_gpt` and `answer_claude`).
   - Claude grades all of them with `eval/benchmark/RUBRIC.md`.
5. **Stage 1 report and demo video (paused):**
   - English .docx with the figures already in `docs/report/figures/`.
   - Video of about 5–6 minutes; the script is still to write.

## 3. Daily commands
- **Backend:** from `backend/`, run `C:\Users\ADMIN\anaconda3\envs\mandarin-speech2text\python.exe -m uvicorn app.main:app --port 8000`. Restart it after any code change.
- **Frontend:** from `frontend/`, run `npm run dev`, then open http://localhost:5173.
- **Health:** http://127.0.0.1:8000/api/health should show llm, embed and web.
- **Kaggle:** `python scripts/kaggle_ctl.py url|stop|quota <service> [--account a1|a2|a3]`.
- **Tests:** from `backend/`, run `python -m pytest -q`.
- **Scenario:** `python eval/scenarios/code_debug.py --lang vi --tag NAME`.
- **60-item eval:** `python eval/run_eval.py --judge`.
- **If you see `getaddrinfo failed` right after a server restart:** run `ipconfig /flushdns`.
- **GPU quota left** on 2026-12-15 (resets 2026-12-19): a1 17.4 h, a2 17.1 h, a3 28.7 h.
