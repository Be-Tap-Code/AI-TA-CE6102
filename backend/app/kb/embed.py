"""Client for the embed server (kaggle/embed, bge-m3 + bge-reranker-v2-m3).

From StudyMate's qa/embed.py. Every failure becomes EmbedError so retrieval
can degrade to BM25-only instead of failing the request.
"""

import asyncio

import httpx
import numpy as np

from app.config import settings
from app.endpoint import EndpointUnavailable, auth_headers, embed_endpoint


class EmbedError(RuntimeError):
    pass


_shared: dict = {}


def _client() -> httpx.AsyncClient:
    """One keep-alive client per event loop (a fresh TLS handshake per call
    through the tunnel is slow and flaky)."""
    loop = asyncio.get_running_loop()
    client = _shared.get("client")
    if client is None or _shared.get("loop") is not loop or client.is_closed:
        client = httpx.AsyncClient(
            timeout=settings.embed_timeout_seconds,
            headers=auth_headers(),
            limits=httpx.Limits(max_keepalive_connections=8, keepalive_expiry=60),
        )
        _shared["client"], _shared["loop"] = client, loop
    return client


async def _post(path: str, payload: dict) -> dict:
    attempts = settings.embed_retries + 1
    for attempt in range(attempts):
        try:
            base = await embed_endpoint.get(force_refresh=attempt > 0)
            resp = await _client().post(f"{base}{path}", json=payload)
            if resp.status_code in (502, 503, 504, 530) and attempt + 1 < attempts:
                await asyncio.sleep(1.0 * (attempt + 1))
                continue
            resp.raise_for_status()
            return resp.json()
        except EndpointUnavailable as exc:
            raise EmbedError(str(exc)) from exc
        except (httpx.TransportError, httpx.TimeoutException) as exc:
            if attempt + 1 >= attempts:
                raise EmbedError(f"embed server unreachable: {exc}") from exc
            await asyncio.sleep(1.0 * (attempt + 1))
        except (httpx.HTTPError, ValueError) as exc:
            raise EmbedError(f"embed server error: {exc}") from exc
    raise EmbedError("embed server unreachable")


# set by tests to a httpx.MockTransport; None = real network
_transport: httpx.AsyncBaseTransport | None = None


async def _embed_ollama(batch: list[str]) -> list[list[float]]:
    """Ollama /api/embed (bge-m3 on this PC)."""
    url = f"{settings.ollama_base_url.rstrip('/')}/api/embed"
    try:
        async with httpx.AsyncClient(timeout=settings.embed_timeout_seconds, transport=_transport) as client:
            resp = await client.post(url, json={"model": settings.ollama_embed_model, "input": batch,
                                                "keep_alive": settings.ollama_keep_alive})
    except (httpx.TransportError, httpx.TimeoutException) as exc:
        raise EmbedError(f"Ollama unreachable at {settings.ollama_base_url}: {exc}") from exc
    if resp.status_code == 404:
        raise EmbedError(f"Ollama has no model {settings.ollama_embed_model!r}: run `ollama pull {settings.ollama_embed_model}`")
    if resp.status_code >= 400:
        raise EmbedError(f"Ollama embed error {resp.status_code}: {resp.text[:200]}")
    try:
        return resp.json()["embeddings"]
    except (KeyError, ValueError) as exc:
        raise EmbedError(f"bad Ollama embed response: {exc}") from exc


async def embed_texts(texts: list[str]) -> list[np.ndarray]:
    vectors: list[np.ndarray] = []
    for i in range(0, len(texts), settings.embed_batch_size):
        batch = texts[i : i + settings.embed_batch_size]
        raws = await _embed_ollama(batch) if settings.local else (await _post("/embed", {"texts": batch}))["vectors"]
        for raw in raws:
            vec = np.asarray(raw, dtype=np.float32)
            norm = np.linalg.norm(vec)
            vectors.append(vec / norm if norm else vec)
    if len(vectors) != len(texts):
        raise EmbedError("embed server returned a wrong number of vectors")
    return vectors


async def rerank_texts(query: str, texts: list[str]) -> list[float]:
    if not texts:
        return []
    if not settings.rerank_enabled:
        raise EmbedError("reranker off")
    scores = [float(x) for x in (await _post("/rerank", {"query": query, "texts": texts}))["scores"]]
    if len(scores) != len(texts):
        raise EmbedError("reranker returned a wrong number of scores")
    return scores


def to_blob(vec: np.ndarray) -> bytes:
    return np.asarray(vec, dtype=np.float32).tobytes()


def from_blob(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)
