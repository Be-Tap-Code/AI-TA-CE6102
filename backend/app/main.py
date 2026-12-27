"""FastAPI entrypoint:  uvicorn app.main:app --reload --port 8000  (from backend/)."""

import asyncio

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import init_db
from app.endpoint import EndpointUnavailable, embed_endpoint, llm_endpoint
from app.routers import chat
from app.web import search as websearch

app = FastAPI(title="CE6102 AI TA")
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"]
)
app.include_router(chat.router)


@app.on_event("startup")
async def _startup() -> None:
    init_db()
    if settings.local and settings.ollama_warmup:
        asyncio.create_task(_warm_up_ollama())


async def _warm_up_ollama() -> None:
    """Load qwen3:8b and bge-m3 into the GPU in the background, so the first student question
    does not wait for the model to load (measured on an RTX 3080: 116 s cold vs about 20 s warm)."""
    base = settings.ollama_base_url.rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            # same num_ctx as real calls, otherwise Ollama reloads the model on the first question
            await client.post(f"{base}/api/chat", json={"model": settings.ollama_llm_model, "messages": [],
                                                        "keep_alive": settings.ollama_keep_alive,
                                                        "options": {"num_ctx": settings.ollama_num_ctx}})
            await client.post(f"{base}/api/embed", json={"model": settings.ollama_embed_model, "input": ["warm up"],
                                                         "keep_alive": settings.ollama_keep_alive})
    except httpx.HTTPError:
        pass  # /api/health reports a missing Ollama or model


@app.get("/api/health")
async def health():
    status = {"provider": settings.provider, "model": settings.model_label}
    if settings.local:
        status |= await _ollama_health()
        status["web"] = "available" if websearch.available() else "not configured"
        return status
    for resolver in (llm_endpoint, embed_endpoint):
        try:
            await resolver.get(force_refresh=True)
            status[resolver.name] = "online"
        except EndpointUnavailable as exc:
            status[resolver.name] = f"offline: {exc}"
    status["web"] = "available" if websearch.available() else "not configured"
    return status


async def _ollama_health() -> dict:
    """llm/embed = "online" when Ollama answers and the two models are pulled."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags")
            resp.raise_for_status()
        names = {m.get("name", "") for m in resp.json().get("models", [])}
    except (httpx.HTTPError, ValueError) as exc:
        down = f"offline: Ollama not reachable at {settings.ollama_base_url} ({exc})"
        return {"llm": down, "embed": down}

    def has(model: str) -> bool:
        return any(n == model or n.split(":")[0] == model or n == f"{model}:latest" for n in names)

    def state(model: str) -> str:
        return "online" if has(model) else f"offline: run `ollama pull {model}`"

    return {"llm": state(settings.ollama_llm_model), "embed": state(settings.ollama_embed_model)}
