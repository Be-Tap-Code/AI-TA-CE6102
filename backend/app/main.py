"""FastAPI entrypoint:  uvicorn app.main:app --reload --port 8000  (from backend/)."""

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
def _startup() -> None:
    init_db()


@app.get("/api/health")
async def health():
    status = {}
    for resolver in (llm_endpoint, embed_endpoint):
        try:
            await resolver.get(force_refresh=True)
            status[resolver.name] = "online"
        except EndpointUnavailable as exc:
            status[resolver.name] = f"offline: {exc}"
    status["web"] = "available" if websearch.available() else "not configured"
    return status
