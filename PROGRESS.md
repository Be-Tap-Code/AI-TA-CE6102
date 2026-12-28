# Final Project progress: Extended AI TA (CE6102)

*Last updated: 2026-12-28 by Tran Minh Quan (Be-Tap-Code) and Nguyen Truong Phuc*

This repo is the team's working copy for the Final Project. It is built on Nguyen Truong Phuc's AI TA ([ntphuc149/CE6102_AITA](https://github.com/ntphuc149/CE6102_AITA)), and its full history is kept. Nguyen Truong Phuc's base already had the planner, the automatic tiers and the critic/rewriter; see `docs/advanced_design.md`. The new work is in the commits after `d65ee69`.

- How to run: [README.md](README.md), section "Run on your own PC with Ollama".
- What changed and why: [docs/final_project_changes.md](docs/final_project_changes.md).
- Real runs on an RTX 3080: [docs/real_run/](docs/real_run/), with the results before and after the fixes.
- **Submission versions:** proposal [docs/final/proposal.md](docs/final/proposal.md), system design [docs/final/system_design.md](docs/final/system_design.md), evaluation [docs/final/evaluation.md](docs/final/evaluation.md). The RTX 3080 drafts in `docs/PROPOSAL.md` and `docs/EVALUATION.md` are kept as supporting material.

## 1. Status against the rubric

| Rubric item (points) | Status | Still to do |
|---|---|---|
| Advanced tiered hints (15) | ✅ Works with the real model: "still stuck" twice moves the tier from 1 to 2 on its own (`stuck_no_progress`) | Quote it in the evaluation |
| Advanced output check (10) | ✅ Judge + rewriter run with the real model. A tier-3 full class is rewritten into a one-step example | Quote it in the evaluation |
| Proposal, 1 page (5) | ✅ [docs/final/proposal.md](docs/final/proposal.md) (489 words, roles from `docs/PROPOSAL.md`) | Team to check names and roles |
| Implementation (25) | ✅ Mostly done (see section 2) | Optional UI polish |
| Evaluation, before vs after (15) | ✅ Two runs, same finding (the judge rewrote the Q1 fact answer). Ollama on the RTX 3080: [docs/EVALUATION.md](docs/EVALUATION.md) (BASIC 146 vs ADVANCED 150). Kaggle fp16, graded blind: [docs/final/evaluation.md](docs/final/evaluation.md) (automatic tier 0.45 → 0.95; judge precision 0.81, recall 0.52; benchmark 170 → 155; latency 30.3 → 57.3 s) | Done. Judge fix re-run: benchmark 164 vs BEFORE 163 (same grading), Q1 back to 17, rewrites better 6 / worse 4 |
| Code runs end to end (5) | ✅ Two setups: one PC with Ollama (Windows, RTX 3080, Quan) and Kaggle (3 accounts, 86 evaluation turns, 0 errors, Nguyen Truong Phuc) | Done |
| Docs: README + system notes (10) | ✅ README (both run modes, document links), change notes, `docs/final/system_design.md` with roles | Team to check |
| Presentation + demo video, ~15 min, English (15) | ❌ | Script, recording; each member presents their own part (no AI voice) |
| Submission | ❌ | Code + docs to eeClass; video link in the Google Form |

## 2. Done so far

| Who | What |
|---|---|
| Nguyen Truong Phuc | Base AI TA: React UI, FastAPI backend, RAG (BM25 + bge-m3 + reranker), planner with automatic tiers, critic/rewriter, output checks, hash-chained log, 3 languages, 146 tests |
| Quan | Ran the whole system on one PC with Ollama (`qwen3:8b` + `bge-m3`), no Kaggle needed (Kaggle mode unchanged) |
| Quan (idea from 又萱) | Info bar under every answer: tier and why, output check, judge verdict, time, model, `[S#]` sources with scores |
| Quan (idea from 又萱) | Log of every blocked draft with the reason, plus `backend/scripts/show_blocked.py` |
| Quan | English is now the default UI and answer language, for the English presentation (VI and 繁中 still available) |
| Quan | First real run on an RTX 3080, with 5 problems found and fixed (below). Added 9 tests, 155 in total, passing on Linux and Windows |
| 艾真 (idea) | Planning hints so they stay coherent. Nguyen Truong Phuc's planner already re-plans every turn (`student_idea`, `tried`, `next_step`, `avoid`) |

The five problems from the real run, and their fixes:

| Problem | Before | After |
|---|---|---|
| Slow first question | 116 s | 25.8 s, because the models are loaded when the backend starts |
| Tier 3 with a full class | The code was stripped, so the student got no example | A one-step example (read one label file) with TODOs |
| "I will not write the whole script" | Repeated at every tier | Said once |
| Tier 2 | Repeated the tier-1 question | A concrete technique (e.g. `cv2.fillPoly`) |
| Info bar | Showed "Judge: pass" on a rewritten reply | Shows "rewritten" |

In real turns, one answer takes about 19–42 s and uses about 10 of 20 GB of VRAM.

Known weakness, kept for the evaluation: at tier 1 the TA sometimes already names the concrete fix (e.g. "use GroupKFold"), and the judge, which is the same model, still passes it.

## 3. Roles (balanced: one area per member)
| Member | Area | Contributions (done + to do) |
|---|---|---|
| 阮長福 Nguyen Truong Phuc (115522605) | Core architecture & advanced tutoring | Base AI TA (backend, React UI, RAG, 3 languages), planner + automatic tiers, judge + rewriter, design doc; Kaggle blind evaluation and the judge fix; presents the system design |
| 陳明君 Tran Minh Quan (115522607) | Local deployment & evaluation | Local Ollama mode, info bar, blocked-draft log, real-GPU testing and fixes, evaluation, proposal; presents the evaluation |
| 鄭又瑄 (115527003) | Transparency design & documentation | Design of the info bar and blocked log (from her Stage 1 TA); README + system notes; UI polish; video editing; presents the transparency features |
| 吳艾真 (115527004) | Hint coherence, testing & delivery | Idea of coherent hint planning (from her Stage 1 TA); testing on other PCs and languages + test report; video script coordination; team lead, eeClass submission; presents the live demo |

Each member presents their own area in the video (about 3–4 minutes each).

## 4. Please test

1. Does it run on your PC? It needs about 10 GB of free GPU memory. Without a GPU, use the Kaggle mode.
2. Ask in your own language. Do zh-TW answers contain Simplified characters, or switch to English?
3. Ask your own Stage 2 questions:
   - When you say "still stuck", does the tier go up on its own?
   - Does any reply leak a full solution?
4. Try the buttons: More hints, New question, Verify log, Export log.
5. Write down any problem in a GitHub Issue, with the question you asked and the reply you got. Screenshots of the info bar help.

## 5. Quick start (Windows + NVIDIA GPU)

```powershell
ollama pull qwen3:8b
ollama pull bge-m3
git clone https://github.com/Be-Tap-Code/AI-TA-CE6102.git
cd AI-TA-CE6102\backend
"AITA_PROVIDER=ollama" | Out-File .env -Encoding ascii
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python scripts\ingest_kb.py
.venv\Scripts\python -m uvicorn app.main:app --port 8000
# second terminal
cd AI-TA-CE6102\frontend
npm install
npm run dev        # then open http://localhost:5173
```

The real-run smoke test (backend must be running) is `python eval/smoke_test.py --out eval/reports`.
