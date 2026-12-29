# System Design: Extended AI TA (CE6102 Final Project)

*Last updated 2026-12-28.*

This page explains how the AI TA works and who did what. For the changes in the Final Project, see [final_project_changes.md](../final_project_changes.md). For the first ADVANCED design, see [advanced_design.md](../advanced_design.md).

All code paths below are under `backend/app/` unless they start with another folder.

## 1. Goal

The AI TA helps students in AI CUP 2026 (Solar Panel Defect Detection and Root Cause Analysis). It guides them. It does not hand over answers:

- It asks for the student's own idea first.
- It gives one hint at a time, in 3 tiers: direction, specific hint, short example (at most 10 lines).
- It uses the AI CUP documents as its source of facts (RAG).
- It checks every reply before the student sees it.
- It logs every turn in a log that cannot be changed without being noticed.

## 2. One turn, step by step

The main function is `tutor/pipeline.py:run_turn`. One student message goes through these steps.

```mermaid
flowchart TD
    A["Student message + action<br/>ask / More hints / New question"] --> B["Button tier<br/>tiers.py: next_state"]
    B --> C["Retrieval<br/>kb/retrieve.py: retrieve<br/>BM25 + bge-m3, RRF, reranker"]
    C --> D["Analyzer / planner, LLM call 1<br/>analyzer.py: analyze_turn<br/>kind, stuck, progress, same_problem,<br/>student_idea, tried, next_step, avoid"]
    D --> E["Tier decision in code<br/>tiers.py: decide_state<br/>stuck + no progress: tier + 1<br/>new problem: new question"]
    E --> F["Prompt<br/>prompts.py: build_messages<br/>fixed TIER RULE + TURN PLAN"]
    F --> G["Qwen3-8B draft, LLM call 2<br/>thinking on for solve and debug turns"]
    G --> H{"Code checks<br/>output_check.py: check_reply"}
    H -- "fail, up to 2 retries" --> G
    H --> I["Critic / judge, LLM call 3<br/>critic.py: critique"]
    I -- "pass" --> K
    I -- "rewrite, or code rules still broken" --> J["Rewriter, LLM call 4<br/>critic.py: rewrite"]
    J --> J2{"Code checks again"}
    J2 -- "pass" --> K
    J2 -- "fail: keep the checked draft" --> K
    K["Finalize<br/>strip code if code rules still fail,<br/>Simplified to Traditional, clean citations"] --> L["Save + hash-chained log<br/>tutor/logger.py: append_turn<br/>info bar, blocked drafts"]
    L --> M["Reply + info bar in the UI"]
```

| Step | What it does | Code |
|---|---|---|
| 1. Button tier | "More hints" moves up one tier (max 3). "New question" resets to tier 1. | `tutor/tiers.py:next_state` |
| 2. Retrieval | BM25 (SQLite FTS5) and bge-m3 vectors, fused with RRF. Then bge-reranker-v2-m3 picks the best chunks. At least 4 sources stay. | `kb/retrieve.py:retrieve` |
| 3. Analyzer / planner | One short LLM call, no thinking, JSON out. It reads the last turns of this question. | `tutor/analyzer.py:analyze_turn` |
| 4. Tier decision | Code decides the tier from the planner's answer. Buttons always win. At most one step per turn. | `tutor/tiers.py:decide_state` |
| 5. Prompt | System prompt + fixed tier rule + 5 example dialogues + sources + the TURN PLAN for this turn. | `tutor/prompts.py:build_messages`, `format_plan` |
| 6. Draft | Qwen3-8B writes the reply. Thinking is on for problem-solving and debug turns. | `llm.py:chat` |
| 7. Code checks | Rules in code: code-line limit per tier, no full `def`/`class`, lint for bad patterns, language, citations, repeats, and more. A failed draft is sent back with a redo note. | `tutor/output_check.py:check_reply`, `redo_instruction` |
| 8. Critic (judge) | A second LLM call with thinking. It reads the draft with the task context and returns a verdict. | `tutor/critic.py:critique` |
| 9. Rewriter | If the verdict is `rewrite`, it turns the draft into a correct hint at the same tier. The rewrite must pass the code checks again. | `tutor/critic.py:rewrite`, `pipeline.py:code_rule_note` |
| 10. Finalize and log | Last resort: strip the code if the code rules still fail. Save the reply, the info bar and every blocked draft. | `pipeline.py:info_bar`, `blocked_attempts`; `tutor/logger.py:append_turn` |

The code checks always have the last word. They are deterministic and have tests.

## 3. BASIC vs ADVANCED

The course brief lists the ADVANCED criteria for the Final Project. This table maps each one to the code.

| Area | BASIC (Stage 1) | ADVANCED criterion (brief) | How we do it | Code |
|---|---|---|---|---|
| Tiered hints | "More hints" button moves the tier up. Code counts the tier. | Detect that the student is still stuck, with no button | The planner sets `stuck`, `progress` and `same_problem`. Code then moves the tier up (`stuck_no_progress`) or starts a new question (`new_problem`). | `analyzer.py:analyze_turn`, `tiers.py:decide_state`, `pipeline.py:run_turn` |
| Tiered hints | Each tier adds a fixed instruction. | Hints build on the student's idea and what they tried | The planner extracts `student_idea` and `tried`. The TURN PLAN tells the tutor to build on the idea and not to repeat what was tried. | `analyzer.py:TurnAnalysis`, `prompts.py:format_plan` |
| Tiered hints | Fixed templates | Tier instructions adapt each turn | Fixed tier rule (`TIER_RULES`) + a TURN PLAN made for this turn: `next_step`, `avoid`, "still stuck: go further". Extra notes for facts, debug turns and full-solution requests. | `prompts.py:TIER_RULES`, `format_plan`, `build_messages` |
| Output check | Block more than 10 code lines or a full function/class | Judge if the reply is a complete solution for this task, not only its length | The critic checks `leaks_solution` (also when the solution is split into small pieces), `technical_errors`, `tier_violation`, `ungrounded` and `repeats_given`. | `critic.py:CRITIC_SYSTEM`, `critique`, `parse_critique` |
| Output check | When blocked, ask Qwen again | Rewrite a blocked reply into a hint, not a refusal | The rewriter must "never just refuse". When the code rules still fail, it gets the exact rule (`code_rule_note`). | `critic.py:REWRITER_SYSTEM`, `rewrite`; `pipeline.py:code_rule_note` |
| Output check | One model | A second model call as judge and rewriter | The judge runs as its own call with thinking on. On Kaggle it is a separate Qwen3-8B on a third account. If it is down, the tutor endpoint is used. | `critic.py:_chat_judge`, `endpoint.py:judge_endpoint` |

## 4. Deployment modes

| | Kaggle (default) | Ollama (local) |
|---|---|---|
| Switch | `AITA_PROVIDER=kaggle` | `AITA_PROVIDER=ollama` |
| Tutor, planner, rewriter | Qwen3-8B, vLLM, float16, 2×T4, account a1 | `qwen3:8b` on `localhost:11434` |
| Embeddings + reranker | bge-m3 + bge-reranker-v2-m3, account a2 | `bge-m3` only, no reranker |
| Judge | Qwen3-8B on account a3 (`<prefix>-llm-a3`) | Same `qwen3:8b`, as a separate call |
| How the backend finds it | Each notebook opens a tunnel and posts its URL to an ntfy topic | Fixed local URL |
| Tools | `scripts/kaggle_ctl.py up / url / stop / quota` | `ollama pull`, warm-up at start-up |
| Needs | 3 Kaggle accounts with GPU quota | One NVIDIA GPU with 10 GB or more |

- Kaggle option with two accounts: `kaggle/llm_embed` runs the judge and the embeddings in one session.
- Vectors are stored with a tag (`ollama:bge-m3` or `BAAI/bge-m3`), so the two modes never mix vectors.
- Settings: `config.py`. Endpoints: `endpoint.py`. LLM calls: `llm.py`.

## 5. Config flags

Set them in `backend/.env` (prefix `AITA_`). The last two are used for the before/after evaluation, to turn one ADVANCED part off at a time.

| Flag | Values (default) | What it does |
|---|---|---|
| `AITA_PROVIDER` | `kaggle` (default) or `ollama` | Where the models run. |
| `AITA_CRITIC_ENABLED` | `true` (default) / `false` | Judge + rewriter on or off. Off: only the code checks. |
| `AITA_ANALYZER_ENABLED` | `true` (default) / `false` | The planner call on or off. Off: no automatic tier and no TURN PLAN, because there is no plan. |
| `AITA_AUTO_TIER_ENABLED` | `true` (default) / `false` | Automatic tier on or off. Off: buttons only, like the Stage 1 TA. |
| `AITA_TURN_PLAN_ENABLED` | `true` (default) / `false` | TURN PLAN on or off. Off: the fixed tier templates only. |
| `AITA_TUTOR_THINKING` | `off`, `auto` (default), `on` | Qwen3 thinking for the tutor. `auto`: only for problem-solving and debug turns. |
| `AITA_RERANK_ENABLED` | `true` (default) | Reranker step. Always off in Ollama mode. |

With both `AITA_AUTO_TIER_ENABLED` and `AITA_TURN_PLAN_ENABLED` off, the tier policy is the Stage 1 BASIC one.

## 6. Log format

- File: `backend/data/logs/turns.jsonl`. One JSON record per line. The app only appends.
- Each record has `seq`, `time` (UTC), `prev_hash` and `hash`. `hash` = SHA-256 of `prev_hash` + the record. A changed, deleted or moved line breaks the chain.
- Check it: `python backend/scripts/verify_log.py`, or the "Verify log" button.
- Show hidden drafts: `python backend/scripts/show_blocked.py`.

Main fields:

| Record | Fields |
|---|---|
| Student (`role: user`) | `thread_id`, `question_no`, `action`, `stage`, `tier`, `lang`, `content`, `web` |
| TA (`role: assistant`) | `content`, `tier`, `stage`, `sources` (chunk ids), `analysis` (planner output), `tier_policy` (tier, reason, button tier), `thinking`, `reasoning` (hidden), `check` (code-check result and `info` for the info bar), `critic` (verdict, issues, rewritten or not), `blocked_drafts`, `blocked_attempts` (each hidden draft with `blocked_by`: `output_check` or `critic`) |
| Error (`role: system`) | `content` = the LLM error |

## 7. Known limits

- **The judge is the same model as the tutor** (Qwen3-8B). It can share the tutor's mistakes. In the real run it passed a wrong F1_TIoU recall formula and a tier-1 reply that named the fix (`docs/real_run/`, `final_project_changes.md` §4). In the evaluation it caught 13 of 25 real problems (precision 0.81, recall 0.52) and passed 5 tier-1 drafts that named the fix ([evaluation.md](evaluation.md)). A judge from another model family is planned.
- **The judge misread the tier rules** in the evaluation run. It sent fact answers at tier 1 to rewrite, and it treated "tier 3: at most 10 lines" as "tier 3 must have code". Its rewrites made 7 of 16 replies worse. A fix of the judge's tier rules is done (179 tests pass). In the re-run, fact answers were safe again (Q1 back to 17) and rewrites helped more often (6 better, 4 worse of 13), but the judge still missed about half of the real problems ([evaluation.md](evaluation.md) section 5).
- **Q4 quantization in Ollama mode.** The default `qwen3:8b` tag in Ollama is 4-bit. Kaggle serves the full Qwen3-8B in float16. Answers can differ between the two modes.
- **No reranker in local mode.** Ollama has no rerank API, so local retrieval uses BM25 + bge-m3 only. Its effect on retrieval quality is not measured yet.
- **Speed.** One turn takes about 19–42 s on an RTX 3080, because the judge runs on every turn with thinking on. On Kaggle, the mean time per turn was 30.3 s without the judge and the automatic tier, and 57.3 s with them ([evaluation.md](evaluation.md)).
- **Fact answers can be long at tier 1.** Facts are not solutions, so they are given in full.

## 8. Roles

| Member | Area | Contributions |
|---|---|---|
| 阮長福 Nguyen Truong Phuc (115522605) | Core architecture & advanced tutoring | Base AI TA (backend, React UI, RAG, 3 languages); planner + automatic tiers; judge + rewriter; design document; Kaggle blind evaluation and the judge fix; presents the system design |
| 陳明君 Tran Minh Quan (115522607) | Local deployment & evaluation | Local Ollama mode; info bar and blocked-draft log; real-GPU testing and fixes; old-vs-new evaluation; proposal; presents the evaluation |
| 鄭又瑄 (115527003) | Transparency design & documentation | Design of the info bar and blocked log; README and system notes; UI polish; video editing; presents the transparency features |
| 吳艾真 (115527004) | Hint coherence, testing & delivery | Idea of coherent hint planning; testing on other PCs and languages + test report; video script coordination; team lead and submission; presents the live demo |

Each member presents their own area in the English demo video. The git history shows who wrote each commit (the base AI TA is the history up to `d65ee69`).
