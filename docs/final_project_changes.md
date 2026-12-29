# Final Project: changes on top of the base AI TA

Base: the AI TA of Nguyen Truong Phuc, branch `main` of `ntphuc149/CE6102_AITA`.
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
- `tests/test_local_mode.py` adds 9 tests. They cover the Ollama payload and the thinking switch, the out-of-tokens retry, an older Ollama, a missing model, embeddings with no rerank, the info bar and the blocked-attempts log for both the output check and the critic.
- 155 tests pass, on Linux and on Windows.
- The system ran end to end on the RTX 3080 with the real `qwen3:8b`: see section 4.

## 4. Fixes from the first real run (RTX 3080 20 GB, Ollama 0.40, qwen3:8b)
| Problem seen with the real model | Fix |
|---|---|
| The first question took 116 s, because the model was loaded on demand. | The backend loads both models when it starts (`ollama_warmup`), with the same `num_ctx` as real calls. After the fix the first question took 25.8 s. |
| At tier 3 the tutor wrote the whole `Dataset` class 3 times. The rewriter kept the class, so its rewrite was rejected and all the code was stripped: the student got no example. | When the code checks still fail after the retries, the draft goes to the rewriter with the exact code rule (`code_rule_note`). The redo prompt now also says "no `class`/`def` line, one step only". After the fix, tier 3 gave a one-step example (read one label file, with TODOs). |
| Every tier started with the same "I will not write the whole script" line. | The decline is asked for only on the turn where the student asks. More hints is not a new request. |
| The info bar showed "Judge: pass" over a reply that the rewriter had written. | The bar now shows `rewrite` when the reply was rewritten (`forced_by_output_check` in the log). |

Measured on real turns:
- A turn took 19–42 s (thinking on for problem-solving turns, plus the judge with thinking).
- VRAM in use was 10.2 of 20 GB.
- The hash chain stayed intact.
- The automatic tier worked: after "I tried X, still stuck" twice, the tier moved from 1 to 2 with reason `stuck_no_progress`, with no button pressed. This was seen both in the smoke test and in the web UI.
- Raw results are in `final_project/logs/smoke.md` (before the fixes) and `smoke2.md` (after).

Weaknesses still seen (for the evaluation section):
- At tier 1 the tutor sometimes already names the concrete fix (for example "split by group with GroupKFold"), and the judge still says pass. The tier-1 rule is not always kept, and the judge, which is the same model, misses it.
- For fact questions (for example how F1_TIoU is computed) the TA gives the full formula at tier 1. This is by design (facts are not solutions), but it is long.

## 5. English is the default language
The final presentation is in English, so the UI and the answers now start in English. Vietnamese and Traditional Chinese are still one click away; a language the user picked is remembered.
- Frontend: `loadLang()` falls back to `en`; EN is the first option; `<html lang="en">`; the empty state and banners take the page language instead of a fixed `vi`.
- Backend: new threads and turns default to `en` (`models.py`, `routers/chat.py`, `pipeline.py`).
- Eval: `eval/scenarios/code_debug.py` defaults to `--lang en`.

## 6. Fixes after the code review (Nguyen Truong Phuc)
- **Judge outage:** the output check forces a rewrite only when the judge answered. The forced verdict is logged (`pipeline.py`).
- **More hints:** keeps the "one step only" rule on later tiers. The decline is said again only for a new typed request (`pipeline.py`, `prompts.py`).
- **Local mode:** a bge-m3 cosine cutoff without the reranker, `num_ctx` 12288 (measured prompts reach about 11.3k tokens), its own database `data/aita_local.db`, and the same thinking temperature as Kaggle (`retrieve.py`, `config.py`, `llm.py`).
- **Before/after switches:** `AITA_AUTO_TIER_ENABLED` and `AITA_TURN_PLAN_ENABLED` (default on) turn the ADVANCED tiers off for the evaluation (`tiers.py`, `pipeline.py`).

## 7. Evaluation and the judge fix (Nguyen Truong Phuc)
- **Evaluation harness:** `eval/final/` runs the same inputs with the ADVANCED features off and on, and grades them blind. Results: `docs/final/evaluation.md`.
- **Judge fix:** the first run showed that the judge blocked fact answers at tier 1 and thought tier 3 must have code (Q1 fell from 17 to 7). Fact turns are now exempt from the tier rules, the judge gets precise T1/T2/T3 rules, and the rewriter keeps the facts and adds no new citations (`critic.py`, `pipeline.py`). Re-run: benchmark 155 to 164, Q1 back to 17.

## 8. Cross-language retrieval in local mode (issue #1)
- **Problem:** in Ollama mode a zh-TW question about the report deadline got the leaderboard dates. BM25 matches only same-language text, so it found only zh-TW evaluation-kit chunks; the summed RRF, with no reranker, pushed out the English timeline that bge-m3 ranked 1st.
- **Fix:** without the reranker, the bge-m3 and BM25 rankings are interleaved instead of summed (`retrieve.py`). The report-date chunks are now at ranks 1, 3, 5 for the zh-TW question (before: none). Kaggle mode is unchanged.

## Tests
- 180 tests pass after sections 6 to 8.

## Not done yet
- A judge from another model family (the same-model judge still misses about half of the real problems).
- Cross-language retrieval with an English search query from the planner, so every language finds the English sources even without the reranker.
