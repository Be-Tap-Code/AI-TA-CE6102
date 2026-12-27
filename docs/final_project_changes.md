# Final Project: changes on top of the base AI TA

Base: the AI TA of Happy (Truong Phuc), branch `main` of `ntphuc149/CE6102_AITA`.
It already had the planner, the automatic tiers and the critic/rewriter (see `advanced_design.md`).
This branch, `local-ollama-extensions`, adds the following.

## 1. Run the whole system on one PC with Ollama
- **Why:** the base needs three Kaggle accounts (tutor, embed, judge) and their GPU quota. For the demo and for the before/after evaluation, the team needs one machine that runs end to end at any time.
- **What:** `AITA_PROVIDER=ollama` switches the tutor, planner, judge and rewriter to `qwen3:8b`, and the embeddings to `bge-m3`, through Ollama on `localhost:11434`. The default is still Kaggle, so nothing changes for the existing setup.
- **Files:**
  - `app/config.py`: provider settings.
  - `app/llm.py`: Ollama `/api/chat`. Its `think` flag switches Qwen3's thinking on or off. If thinking uses up the tokens, the call is retried without it. An Ollama without the flag is also handled.
  - `app/kb/embed.py`: Ollama `/api/embed`.
  - `app/kb/retrieve.py`: the rerank step is skipped, and each source keeps its bge-m3 cosine.
  - `app/tutor/pipeline.py`: the web-search suggestion uses the cosine when there is no reranker.
  - `app/main.py`: `/api/health` checks that Ollama is up and that both models are pulled.
- **Vectors:** local vectors are stored under the tag `ollama:bge-m3`, so they are never mixed with the Kaggle ones.

## 2. Info bar under every answer (idea from 又萱's AI TA)
One block under each reply shows:
- the hint tier, and why it is that tier (automatic "still stuck" / "new problem", or a button);
- how many drafts the output check blocked and how many rewrites there were;
- the judge's verdict;
- the response time, the model, and whether thinking was on;
- the `[S#]` sources with their scores.

It is saved with the message (`check.info`), so it is still there after a reload, and it is also written to the log. The text is in vi, en and zh-TW.
- **Files:** `pipeline.info_bar()` and `frontend/src/components/Message.jsx` (`InfoBar`, plus `info` in `i18n.js`).

## 3. Log of blocked replies (idea from 又萱's AI TA)
- **What:** each assistant record now has `blocked_attempts`. It lists every draft the student did not see, with `blocked_by` (`output_check` with its reasons and code lines, or `critic` with the judge's issues). The old `blocked_drafts` list is kept.
- **Viewer:** `scripts/show_blocked.py` prints them next to the reply that was shown.

## Tests
- `tests/test_local_mode.py` adds 7 tests (153 in total). They cover the Ollama payload and the thinking switch, the out-of-tokens retry, an older Ollama, a missing model, embeddings with no rerank, the info bar and the blocked-attempts log for both the output check and the critic.
- An end-to-end run against a stand-in Ollama server (ingest → one turn → log verify) also passed. The real `qwen3:8b` has not been run in this branch yet.

## Not done yet
- A per-turn hint plan (艾真's idea) was not added as a separate feature. The base planner already re-plans every turn: it builds a TURN PLAN with `student_idea`, `tried`, `next_step` and `avoid`.
- The before/after evaluation on the Stage 2 questions (old TA vs this one) is still to do. It must run with the real model.
- Roles are still to be filled in by the team.
