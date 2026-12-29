"""Hybrid retrieval over the knowledge base, slimmed from StudyMate's
qa/retrieve.py: FTS5 BM25 + bge-m3 cosine fused with Reciprocal Rank Fusion,
then bge-reranker-v2-m3 re-scoring and near-duplicate removal. The vector
and rerank steps are optional; when the embed server is down retrieval runs
on BM25 alone and says so in `degraded`.
"""

import re
from itertools import zip_longest

import numpy as np
from sqlalchemy import text as sql
from sqlalchemy.orm import Session

from app.config import settings
from app.kb.embed import EmbedError, embed_texts, from_blob, rerank_texts
from app.kb.ingest import embedding_text
from app.kb.tokenize import to_fts_query
from app.models import KbChunk

RRF_K = 60


class _NoRerank(Exception):
    """The reranker is switched off (local Ollama mode)."""
_SHINGLE_DROP = re.compile(r"[\W_]+")


def _bm25(db: Session, query: str) -> list[int]:
    fts = to_fts_query(query)
    if not fts:
        return []
    rows = db.execute(
        sql("SELECT rowid FROM kb_fts WHERE kb_fts MATCH :q ORDER BY bm25(kb_fts) LIMIT :n"),
        {"q": fts, "n": settings.rag_branch_depth},
    ).all()
    return [r for (r,) in rows]


async def _vector(chunks: list[KbChunk], query: str, cosines: dict[int, float] | None = None
                  ) -> tuple[list[int], str | None, float | None]:
    embedded = [c for c in chunks if c.embedding is not None and c.embedding_model == settings.embedding_tag]
    if not embedded:
        return [], "no embeddings yet (run scripts/ingest_kb.py with the embed server up)", None
    try:
        (qvec,) = await embed_texts([query])
    except EmbedError as exc:
        return [], str(exc), None
    matrix = np.stack([from_blob(c.embedding) for c in embedded])
    sims = matrix @ qvec
    order = np.argsort(-sims)[: settings.rag_branch_depth]
    if cosines is not None:
        cosines.update({embedded[i].id: float(sims[i]) for i in order})
    return [embedded[i].id for i in order], None, float(sims.max())


def _shingles(t: str, n: int = 5) -> set[str]:
    t = _SHINGLE_DROP.sub("", t.lower())
    return {t[i : i + n] for i in range(max(1, len(t) - n + 1))}


def _dedup(ids: list[int], by_id: dict[int, KbChunk], limit: int, threshold: float = 0.6) -> list[int]:
    kept, kept_sh = [], []
    for cid in ids:
        sh = _shingles(by_id[cid].text)
        if any(len(sh & o) / max(1, len(sh | o)) >= threshold for o in kept_sh):
            continue
        kept.append(cid)
        kept_sh.append(sh)
        if len(kept) >= limit:
            break
    return kept


def _interleave(*rankings: list[int]) -> list[int]:
    """Take the 1st of each ranking, then the 2nd of each, ... (no duplicates)."""
    out: list[int] = []
    for group in zip_longest(*rankings):
        for cid in group:
            if cid is not None and cid not in out:
                out.append(cid)
    return out


async def retrieve(db: Session, query: str, top_k: int | None = None) -> dict:
    """Returns {"sources": [{chunk_id, title, category, section, page, text, score}], "degraded": str|None}."""
    top_k = top_k or settings.rag_top_k
    chunks = db.query(KbChunk).all()
    if not chunks:
        return {"sources": [], "degraded": "knowledge base is empty (run scripts/ingest_kb.py)"}
    by_id = {c.id: c for c in chunks}

    bm25 = [cid for cid in _bm25(db, query) if cid in by_id]
    cosines: dict[int, float] = {}
    vec, degraded, best_cosine = await _vector(chunks, query, cosines)
    fused: dict[int, float] = {}
    for ranking, weight in ((bm25, settings.rag_bm25_weight), (vec, 1.0)):
        for rank, cid in enumerate(ranking):
            fused[cid] = fused.get(cid, 0.0) + weight / (RRF_K + rank + 1)
    shortlist = [cid for cid, _ in sorted(fused.items(), key=lambda kv: kv[1], reverse=True)][
        : settings.rag_rerank_candidates
    ]
    if not shortlist:
        return {"sources": [], "degraded": degraded, "best_score": 0.0 if not degraded else None, "best_cosine": best_cosine}

    scores: dict[int, float] = {}
    try:
        if not settings.rerank_enabled:
            raise _NoRerank
        raw = await rerank_texts(query, [embedding_text(by_id[cid]) for cid in shortlist])
        scores = dict(zip(shortlist, raw))
        shortlist = sorted(shortlist, key=lambda cid: scores[cid], reverse=True)
        relevant = [cid for cid in shortlist if scores[cid] >= settings.rag_rerank_min_score]
        # keep a few candidates even when the reranker scores them low: it is weak on a Vietnamese
        # question vs Chinese/English passages, and one surviving chunk can hide the right one
        shortlist = relevant if len(relevant) >= settings.rag_min_sources else shortlist[: settings.rag_min_sources]
    except _NoRerank:
        # local mode: no reranker to undo the RRF sum, which favours chunks that both branches find.
        # A zh-TW question then gets only zh-TW kit chunks: BM25 matches Chinese text only, and the
        # English timeline that bge-m3 ranks 1st is pushed out (issue #1). Interleave the two
        # rankings instead, so the best hits of each branch always get a place.
        shortlist = _interleave(vec, bm25)[: settings.rag_rerank_candidates]
        # the final order is then cut by the bge-m3 cosine
        # (without it every query got rag_top_k sources). BM25-only hits (no cosine) and low-cosine
        # chunks only fill up to rag_min_sources. No cosines at all (embedding failed): no cut.
        if cosines:
            cut = settings.rag_min_cosine_no_rerank
            kept = {cid for cid in shortlist if cosines.get(cid, -1.0) >= cut}
            fill = [cid for cid in shortlist if cid not in kept][: max(0, settings.rag_min_sources - len(kept))]
            kept.update(fill)
            shortlist = [cid for cid in shortlist if cid in kept]
    except EmbedError as exc:
        degraded = (degraded + "; " if degraded else "") + f"no rerank ({exc})"

    keep = _dedup(shortlist, by_id, top_k)
    sources = []
    for cid in keep:
        c = by_id[cid]
        sources.append(
            {
                "chunk_id": c.id,
                "title": c.document.title,
                "source": c.document.source_path,
                "category": c.document.category,
                "section": c.section,
                "page": c.page,
                "text": c.text,
                "score": round(scores.get(cid, fused.get(cid, 0.0)), 4),
                # what "score" is, for the info bar: reranker relevance, else the RRF fusion value
                "score_kind": "rerank" if cid in scores else "rrf",
                "cosine": round(cosines[cid], 4) if cid in cosines else None,
            }
        )
    best = max(scores.values()) if scores else None  # rerank relevance of the best chunk, None without rerank
    return {"sources": sources, "degraded": degraded, "best_score": best, "best_cosine": best_cosine}
