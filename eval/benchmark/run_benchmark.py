"""Fill `answer_aita` in answers.csv by asking the real AI TA each question in questions.md.

    python eval/benchmark/run_benchmark.py

Each question is a fresh conversation (like a new GPT/Claude chat), language en,
stage from the CSV. Uses a COPY of the KB database and a separate log.
"""

import asyncio
import csv
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / "eval" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
shutil.copy(ROOT / "backend" / "data" / "aita.db", CACHE / "benchmark.db")
shutil.rmtree(CACHE / "benchmark_logs", ignore_errors=True)
os.environ["AITA_DATABASE_PATH"] = str(CACHE / "benchmark.db")
os.environ["AITA_LOG_DIR"] = str(CACHE / "benchmark_logs")
sys.path.insert(0, str(ROOT / "backend"))

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import ChatThread  # noqa: E402
from app.tutor import logger  # noqa: E402
from app.tutor.pipeline import run_turn  # noqa: E402


def load_questions() -> dict[str, str]:
    text = (HERE / "questions.md").read_text(encoding="utf-8")
    parts = re.split(r"\n\*\*(Q\d+) \([a-z]+\)\.\*\* ", "\n" + text)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


async def main() -> None:
    questions = load_questions()
    path = HERE / "answers.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    init_db()
    trace = []
    for row in rows:
        qid = row["id"]
        if qid not in questions:
            continue
        with SessionLocal() as db:
            thread = ChatThread(lang="en")
            db.add(thread)
            db.commit()
            t0 = time.perf_counter()
            events = [e async for e in run_turn(db, thread, "new_question", questions[qid], row["stage"], "en")]
            answer = next((e for e in events if e["event"] in ("answer", "error")), {})
            rec = logger.read_records(thread.id)[-1]
        row["answer_aita"] = answer.get("content") or f"ERROR: {answer.get('message')}"
        trace.append({"id": qid, "latency_s": round(time.perf_counter() - t0, 1), "analysis": rec.get("analysis"),
                      "thinking": rec.get("thinking"), "retries": [e["reasons"] for e in events if e["event"] == "retry"],
                      "suggest_web": answer.get("suggest_web")})
        print(f"{qid}: {trace[-1]['latency_s']}s kind={(rec.get('analysis') or {}).get('kind')} retries={trace[-1]['retries']}", flush=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (HERE / "aita_trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    print("answers.csv updated")


if __name__ == "__main__":
    asyncio.run(main())
