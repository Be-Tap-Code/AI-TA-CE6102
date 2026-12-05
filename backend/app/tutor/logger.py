"""Conversation log: every turn is saved automatically with its time and AI CUP stage.

Append-only JSONL with a SHA-256 hash chain: each record stores the previous
record's hash and its own hash over (prev_hash + canonical JSON of the
record). Editing, deleting or reordering any line breaks the chain, which
scripts/verify_log.py detects. The app never rewrites the file.
"""

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings

GENESIS = "0" * 64
_lock = threading.Lock()


def log_path() -> Path:
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    return settings.log_dir / "turns.jsonl"


def _canonical(record: dict) -> str:
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(prev_hash: str, record: dict) -> str:
    return hashlib.sha256((prev_hash + _canonical(record)).encode("utf-8")).hexdigest()


def _last_hash(path: Path) -> tuple[str, int]:
    if not path.exists() or path.stat().st_size == 0:
        return GENESIS, 0
    with path.open("rb") as f:
        lines = f.read().splitlines()
    last = json.loads(lines[-1])
    return last["hash"], last["seq"]


def append_turn(record: dict) -> dict:
    """record: thread_id, question_no, role, stage, tier, lang, content, ... -> stored record."""
    path = log_path()
    with _lock:
        prev_hash, seq = _last_hash(path)
        body = {
            "seq": seq + 1,
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **record,
            "prev_hash": prev_hash,
        }
        stored = {**body, "hash": _digest(prev_hash, body)}
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(stored, ensure_ascii=False) + "\n")
    return stored


def verify(path: Path | None = None) -> tuple[bool, int, str]:
    """Returns (ok, records checked, message)."""
    path = path or log_path()
    if not path.exists():
        return True, 0, "no log yet"
    prev, n = GENESIS, 0
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            return False, n, f"line {lineno}: blank line inserted"
        try:
            rec = json.loads(line)
        except ValueError:
            return False, n, f"line {lineno}: not valid JSON"
        stored_hash = rec.pop("hash", None)
        if rec.get("prev_hash") != prev:
            return False, n, f"line {lineno}: chain broken (a record was removed, reordered or edited before it)"
        if _digest(prev, rec) != stored_hash:
            return False, n, f"line {lineno}: content was modified"
        if rec.get("seq") != n + 1:
            return False, n, f"line {lineno}: unexpected sequence number"
        prev, n = stored_hash, n + 1
    return True, n, "ok"


def read_records(thread_id: int | None = None) -> list[dict]:
    path = log_path()
    if not path.exists():
        return []
    records = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [r for r in records if thread_id is None or r.get("thread_id") == thread_id]
