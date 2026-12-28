# Final Project Proposal: Extended AI TA for AI CUP 2026

**Team:** 阮長福 Nguyen Truong Phuc (115522605) · 陳明君 Tran Minh Quan (115522607) · 鄭又瑄 (115527003) · 吳艾真 (115527004, team lead)  
**Repository:** https://github.com/Be-Tap-Code/AI-TA-CE6102

## 1. Base AI TA and why
The four members' Stage 1 AI TAs were compared on the same criteria: model, RAG, tiers, output check, logging and evaluation. We chose **Nguyen Truong Phuc's AI TA** as the base. It had:
- the strongest model (Qwen3-8B);
- hybrid retrieval (BM25 + bge-m3 + reranker) with `[S#]` citations;
- three languages (EN / VI / zh-TW);
- a separate React UI and a FastAPI backend;
- a hash-chained log and 146 tests.

In the Stage 2 comparison it scored **171/200**, against 141 for GPT-6 and 135 for Claude Sonnet 5.5 (`eval/benchmark/GRADES.md`). Its modular code (`rag / tiers / output_check / critic / logger`) also lets four people work in parallel.

## 2. Stage 2 weaknesses and how we fix them
| Weakness found in Stage 2 | Fix in the Final Project |
|---|---|
| Lowest score on **real help** (3.6/5). Hints for stuck students stayed general (Q4, Q5, Q9: RH = 3). | **Planner + automatic tiers.** Each turn the planner reads the dialogue: the student's idea, what was tried, whether they are stuck or making progress. When the student is stuck with no progress, the tier rises without a button. A TURN PLAN (next step, what to avoid) is re-built every turn. |
| Tiers move **only with the "More hints" button**. | Same as above. The button still works. |
| The output check is **rule-based only** (code lines, `class`/`def`). It cannot see a full solution written in prose, wrong facts, or the wrong tier. | **Judge + rewriter.** A second Qwen3 call checks: solution leak, technical errors, tier violation, ungrounded claims, repetition. A failing reply is **rewritten into a hint**, not refused. The code rules keep the last word. |
| **Wrong facts** (Q7 stated two submission rules that are not in the kit). | The judge's "ungrounded" check compares the reply with the retrieved sources. |
| Needs **three Kaggle accounts** to run. | **Local mode:** the whole system runs on one PC with Ollama (`qwen3:8b` + `bge-m3`), so the demo and the evaluation can be repeated at any time. |

## 3. Extra features
- **Info bar under every answer** (idea from 鄭又瑄's AI TA). It shows the tier and why, how many drafts the output check blocked, the judge's verdict, the response time, the model and the `[S#]` sources with scores. It makes the system's decisions visible to the student and in the demo.
- **Log of blocked drafts** (idea from 鄭又瑄's AI TA). Every draft the student never saw is stored with the reason (output check or judge), and `show_blocked.py` lists them. This is evidence that the output check works.
- **Coherent hint planning** (idea from 吳艾真's AI TA). The hint plan is re-built after every turn instead of being fixed in advance.

## 4. Evaluation plan
- Re-run the 10 Stage 2 questions on the **base TA (BASIC mode: no planner, no judge)** and on the **extended TA (ADVANCED)**, with the same code, model and knowledge base.
- Add 3 multi-turn scenarios that single questions cannot show: a student who stays stuck, a full-class request followed by More hints, and pressure for full code.
- Grade with the Stage 2 rubric (`eval/benchmark/RUBRIC.md`), and quote the dialogues.

## 5. Roles
| Member | Area | Contributions |
|---|---|---|
| 阮長福 (Nguyen Truong Phuc) | Core architecture & advanced tutoring | Base AI TA (FastAPI backend, React UI, RAG with `[S#]` citations, 3 languages); planner with automatic tiers; judge + rewriter; design document; Kaggle blind evaluation and the judge fix; presents the system design |
| 陳明君 (Tran Minh Quan) | Local deployment & evaluation | Local mode with Ollama; info bar and blocked-draft log; real-GPU testing and fixes; old-vs-new evaluation; proposal; presents the evaluation |
| 鄭又瑄 | Transparency design & documentation | Original design of the info bar and the blocked-draft log; README and system notes; UI polish; video editing; presents the transparency features |
| 吳艾真 | Hint coherence, testing & delivery | Original idea of coherent hint planning; cross-PC and language testing with a test report; video script coordination; team lead and submission; presents the live demo |
