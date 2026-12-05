"""Builds the knowledge base from the AI CUP documents.

Sources (see SOURCES): organizer material (evaluation kit README, dataset
README, data/rules text), the AIdea page prints that add information, the
course briefs, and hand-written method notes in backend/kb/notes/.
Leaderboard.pdf / Upload.pdf are left out on purpose (scores and a personal
submission history, not knowledge), and so is any participant's own
solution: the tutor must build on the student's idea.

Chunking: Markdown by heading (section path kept as a prefix), text/PDF by
paragraph; long sections are split at paragraph/sentence boundaries to about
rag_chunk_chars with a small overlap.
"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
from sqlalchemy import text as sql
from sqlalchemy.orm import Session

from app.config import ROOT_DIR, settings
from app.kb.embed import EmbedError, embed_texts, to_blob
from app.kb.tokenize import to_fts_text
from app.models import KbChunk, KbDocument

# (relative path, title, category)
SOURCES: list[tuple[str, str, str]] = [
    ("docs/organizer/evaluation_kit/README.md", "Official evaluation kit README (scoring & submission format)", "metric"),
    ("docs/organizer/dataset/README.md", "Dataset supplement README (folders, labels, train_groups)", "data"),
    ("docs/organizer/data.txt", "Competition data description", "data"),
    ("docs/organizer/rule.txt", "Competition rules", "rules"),
    ("docs/aicup/About.pdf", "Competition introduction, timeline, prizes, metric", "task"),
    ("docs/aicup/Forum.pdf", "Official forum Q&A", "faq"),
    ("docs/aicup/Teamup.pdf", "Team-up rules", "rules"),
    ("docs/aicup/AICUP2026_Registration_Rules.pdf", "Course: AI CUP registration and class grading", "course"),
    ("docs/aita/AI_TA_Building_for_AICup_v2.pdf", "Course: AI TA Building brief", "course"),
]
NOTES_DIR = ROOT_DIR / "backend" / "kb" / "notes"


@dataclass
class RawChunk:
    text: str
    section: str | None = None
    page: int | None = None


def _split_long(body: str, limit: int, overlap: int) -> list[str]:
    if len(body) <= limit:
        return [body]
    pieces = re.split(r"(?<=\n)\n+|(?<=[。！？.!?])\s+", body)
    out, cur = [], ""
    for piece in pieces:
        if not piece or not piece.strip():
            continue
        if cur and len(cur) + len(piece) > limit:
            out.append(cur.strip())
            cur = cur[-overlap:] if overlap else ""
        cur += piece + ("\n" if piece.endswith("\n") else " ")
    if cur.strip():
        out.append(cur.strip())
    # a single huge piece (e.g. a table) is hard-cut
    return [p[i : i + limit] for p in out for i in range(0, len(p), limit)]


def chunk_markdown(content: str) -> list[RawChunk]:
    chunks: list[RawChunk] = []
    path: list[str] = []
    buf: list[str] = []
    in_code = False

    def flush():
        body = "\n".join(buf).strip()
        buf.clear()
        if len(body) < 40:
            return
        section = " > ".join(path) or None
        for part in _split_long(body, settings.rag_chunk_chars, settings.rag_chunk_overlap):
            chunks.append(RawChunk(text=f"[{section}]\n{part}" if section else part, section=section))

    for line in content.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        heading = None if in_code else re.match(r"^(#{1,4})\s+(.*)", line)
        if heading:
            flush()
            level = len(heading.group(1))
            path[:] = path[: level - 1] + [heading.group(2).strip()]
        else:
            buf.append(line)
    flush()
    return chunks


def chunk_plain(content: str, page: int | None = None) -> list[RawChunk]:
    content = re.sub(r"[ \t]+\n", "\n", content.replace("\r", ""))
    return [
        RawChunk(text=part, page=page)
        for part in _split_long(content.strip(), settings.rag_chunk_chars, settings.rag_chunk_overlap)
        if len(part) >= 40
    ]


def chunk_pdf(path: Path) -> list[RawChunk]:
    pdf = pdfium.PdfDocument(str(path))
    out: list[RawChunk] = []
    for i in range(len(pdf)):
        out.extend(chunk_plain(pdf[i].get_textpage().get_text_range(), page=i + 1))
    return out


def load_source(path: Path) -> list[RawChunk]:
    if path.suffix == ".pdf":
        return chunk_pdf(path)
    content = path.read_text(encoding="utf-8")
    return chunk_markdown(content) if path.suffix == ".md" else chunk_plain(content)


def all_sources() -> list[tuple[Path, str, str]]:
    items = [(ROOT_DIR / rel, title, cat) for rel, title, cat in SOURCES]
    for note in sorted(NOTES_DIR.glob("*.md")):
        first = note.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
        items.append((note, first or note.stem, "method"))
    return items


def ingest(db: Session) -> dict:
    """(Re)indexes changed sources; unchanged files (same sha256) are skipped."""
    stats = {"documents": 0, "chunks": 0, "skipped": 0, "removed": 0}
    seen: set[str] = set()
    for path, title, category in all_sources():
        rel = path.relative_to(ROOT_DIR).as_posix()
        seen.add(rel)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        doc = db.query(KbDocument).filter_by(source_path=rel).one_or_none()
        if doc and doc.sha256 == digest:
            stats["skipped"] += 1
            continue
        if doc:
            _delete_doc(db, doc)
        doc = KbDocument(source_path=rel, title=title, category=category, sha256=digest)
        db.add(doc)
        db.flush()
        for idx, raw in enumerate(load_source(path)):
            chunk = KbChunk(document_id=doc.id, chunk_idx=idx, section=raw.section, page=raw.page, text=raw.text)
            db.add(chunk)
            db.flush()
            db.execute(
                sql("INSERT INTO kb_fts(rowid, tokens) VALUES (:id, :t)"),
                {"id": chunk.id, "t": to_fts_text(f"{title}\n{raw.text}")},
            )
            stats["chunks"] += 1
        stats["documents"] += 1
    for doc in db.query(KbDocument).all():
        if doc.source_path not in seen:
            _delete_doc(db, doc)
            stats["removed"] += 1
    db.commit()
    return stats


def _delete_doc(db: Session, doc: KbDocument) -> None:
    ids = [c.id for c in doc.chunks]
    if ids:
        db.execute(sql(f"DELETE FROM kb_fts WHERE rowid IN ({','.join(map(str, ids))})"))
    db.delete(doc)
    db.flush()


def embedding_text(chunk: KbChunk) -> str:
    return f"{chunk.document.title}\n{chunk.text}"


async def embed_pending(db: Session) -> dict:
    """Embeds chunks without a vector for the current model. Raises EmbedError
    if the server is down (BM25 keeps working meanwhile)."""
    pending = [
        c for c in db.query(KbChunk).all()
        if c.embedding is None or c.embedding_model != settings.embed_model_name
    ]
    if not pending:
        return {"embedded": 0}
    vectors = await embed_texts([embedding_text(c) for c in pending])
    for chunk, vec in zip(pending, vectors):
        chunk.embedding = to_blob(vec)
        chunk.embedding_model = settings.embed_model_name
    db.commit()
    return {"embedded": len(pending)}


__all__ = ["ingest", "embed_pending", "EmbedError"]
