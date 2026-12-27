# CE6102 AI TA — AI CUP 2026 Solar Panel Defect Tutor

> **Final Project (team):** the extended AI TA. It is built on Happy's AI TA ([ntphuc149/CE6102_AITA](https://github.com/ntphuc149/CE6102_AITA)), with its history kept.
> For the team status, roles and what to test, see **[PROGRESS.md](PROGRESS.md)**. For the changes, see [docs/final_project_changes.md](docs/final_project_changes.md).

A guided AI teaching assistant for **AI CUP 2026 — Solar Panel Defect Detection and Root Cause Analysis** (few-shot learning, data generation, multimodal VLMs).

The AI TA guides students toward answers instead of handing them over:
- asks for the student's own idea first;
- gives one hint at a time in 3 tiers (direction → specific hint → short example ≤ 10 lines);
- grounds answers in AI CUP documents (RAG);
- checks every reply in code before the student sees it (blocks full solutions);
- logs every turn (time, AI CUP stage, tier) in a tamper-evident log.

UI and answers: **English** (default) · Tiếng Việt · 繁體中文.

## Stack
- LLM: Qwen3-8B on vLLM (Kaggle 2×T4), OpenAI-compatible API, **or** `qwen3:8b` on Ollama on your own PC (see below)
- Retrieval: SQLite FTS5 (BM25) + bge-m3 embeddings + bge-reranker-v2-m3
- Backend: FastAPI · Frontend: React + Vite + Tailwind

## Run on your own PC with Ollama (no Kaggle)

Tested setup: Windows, one NVIDIA GPU with 10 GB or more (e.g. RTX 3080), Ollama 0.9 or newer.

1. Pull the models:
   ```powershell
   ollama pull qwen3:8b
   ollama pull bge-m3
   ```
2. Backend: create `backend/.env` with one line, `AITA_PROVIDER=ollama`, then run from `backend/`:
   ```powershell
   pip install -r requirements.txt
   python scripts/ingest_kb.py          # builds the knowledge base (BM25 + bge-m3 vectors)
   python -m uvicorn app.main:app --port 8000
   ```
3. Frontend, from `frontend/`: `npm install`, then `npm run dev`. Open http://localhost:5173.
4. Check http://127.0.0.1:8000/api/health. `llm` and `embed` should both say `online`.

In local mode the tutor, the planner, the judge and the rewriter all use `qwen3:8b`. The judge still runs as a separate call with thinking on. Retrieval uses BM25 + bge-m3; the bge-reranker step is off, because Ollama has no rerank API.

Useful scripts, from `backend/`:
- `python scripts/verify_log.py`: checks the hash chain of the log.
- `python scripts/show_blocked.py`: shows every draft the student never saw, and why (output check or judge).

## Layout
```
docs/      competition docs (aicup/) and course brief (aita/)
kaggle/    model-serving notebooks + kernel metadata
backend/   FastAPI app, knowledge base, tutor logic
frontend/  chat UI
eval/      answer-quality evaluation suite
scripts/   helper scripts (Kaggle launch, ...)
```

Status: Final Project in progress. The advanced tiers and the judge/rewriter run end to end on one PC with Ollama (see [PROGRESS.md](PROGRESS.md)).
