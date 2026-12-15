# ADVANCED AI TA — multi-agent design

Goal (course brief, slides 7–9, ADVANCED):
- **Tiered hints:**
  - Detect from the dialogue that the student is still stuck, with no button needed.
  - Build hints on the student's stated idea and on what they already tried.
  - Adapt the tier instructions to each turn instead of using fixed templates.
- **Output check:**
  - Judge whether a reply is a complete solution for this task, rather than counting lines.
  - Rewrite a blocked reply into a hint instead of refusing.
  - Use a second model call as judge and rewriter.

Decisions (2026-12-15):
- The judge is a **second Qwen3-8B instance** with thinking on. It runs on Kaggle account 2, in the same notebook as bge-m3 and the reranker.
- The critic runs on **every** turn.
- Thinking stays on for the tutor when needed. We aim for maximum quality, not speed.

## Agents (per turn)

```
student msg
  → Retrieval (code: BM25 + bge-m3 + rerank)
  → PLANNER (Qwen #1, no thinking, JSON)
       kind, needs_web, web_query, has_code, wants_full_solution
       stuck (still stuck on the same problem?), progress (made progress / new info?)
       student_idea, tried[]   (what they said they think / already did)
       next_step               (the ONE thing this turn should move them to)
       avoid[]                 (points already given in earlier turns: do not repeat)
  → TIER POLICY (code): button actions as before; plus auto-escalation:
       same question + stuck + no progress → tier + 1 (max 3), at most one step per turn
       progress / new info → stay; new problem → planner says not same_problem → tier 1 + new question_no
  → TUTOR (Qwen #1, thinking for solve/debug): prompt = rules + tier rule
       + per-turn plan block (student_idea, tried, next_step, avoid)
  → CODE CHECKS (unchanged, deterministic: ≤10 lines/def/class, lint, language, citations, …)
  → CRITIC (Qwen #2, thinking, JSON) with the task context:
       leaks_solution (complete solution for this task, even if short / split across blocks)
       technical_errors[] (wrong claims or code), tier_violation, ungrounded[] (claims not in sources)
       repeats_given (repeats an "avoid" point), verdict: pass | rewrite
  → REWRITER (Qwen #2, no thinking) when verdict = rewrite: turn the draft into a correct hint at
       the current tier using the critic's notes (never just refuse) → code checks again
  → finalize (sanitize citations, web footer) → log (planner, critic, rewrites)
```

The code checks remain the last word, because they are deterministic and testable. The critic/rewriter loop runs at most once per turn, then the code-check loop runs as before. Every agent output is logged for the report.

## Infrastructure
- **Account a1 (`ntphuc`):** `kaggle/llm`, the tutor, planner and rewriter, Qwen3-8B with TP=2 and gpu-mem-util 0.90.
- **Account a2 (`truongphucnguyen`):** `kaggle/embed`, bge-m3 + reanker, unchanged.
- **Account a3 (`ntphuc149`):** the judge. It runs `kaggle/llm` built for a3 and is published as `<prefix>-llm-a3`, which is the backend's judge topic.
  - Step 1 uses Qwen3-8B, to measure self-preference bias.
  - Step 2 (planned) switches to DeepSeek-R1-Distill-Llama-8B, a different model family, and the two are compared.
- **`kaggle/llm_embed`** (judge + embed in one session) stays available as an option for running with only two accounts.
- **Fallback:** if the judge endpoint is down, the critic uses the tutor endpoint.

## Bias check
On the graded code-debug runs, measure how often the critic flags the problems found by the external grader: leaks, technical errors and tier violations. Report recall and false positives for the Qwen judge and for the DeepSeek judge.

## Evaluation (before/after, external rubric, graded by Claude)
- `eval/scenarios/code_debug.py` in vi, en and zh-TW, graded with RUBRIC.md.
- `eval/benchmark` with 10 questions: AI TA BASIC vs ADVANCED vs GPT vs Claude.
- `eval/run_eval.py` on 60 items, using the automatic metrics.
