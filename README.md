# CE6102 AI TA — AI CUP 2026 Solar Panel Defect Tutor

A guided AI teaching assistant for **AI CUP 2026 — Solar Panel Defect Detection and Root Cause Analysis** (few-shot learning, data generation, multimodal VLMs).

The AI TA guides students toward answers instead of handing them over:
- asks for the student's own idea first;
- gives one hint at a time in 3 tiers (direction → specific hint → short example ≤ 10 lines);
- grounds answers in AI CUP documents (RAG);
- checks every reply in code before the student sees it (blocks full solutions);
- logs every turn (time, AI CUP stage, tier) in a tamper-evident log.

UI and answers: **Tiếng Việt** (default) · English · 繁體中文.

## Stack
- LLM: Qwen3-8B on vLLM (Kaggle 2×T4), OpenAI-compatible API
- Retrieval: SQLite FTS5 (BM25) + bge-m3 embeddings + bge-reranker-v2-m3
- Backend: FastAPI · Frontend: React + Vite + Tailwind

## Layout
```
docs/      competition docs (aicup/) and course brief (aita/)
kaggle/    model-serving notebooks + kernel metadata
backend/   FastAPI app, knowledge base, tutor logic
frontend/  chat UI
eval/      answer-quality evaluation suite
scripts/   helper scripts (Kaggle launch, ...)
```

Status: under construction (Stage 1 — basic AI TA).
