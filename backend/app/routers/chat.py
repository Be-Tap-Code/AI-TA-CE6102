"""Chat API. A turn is streamed as Server-Sent Events (fetch + reader on the
client, since EventSource cannot POST), following StudyMate's routers/qa.py:
the student's message is persisted first, then progress events, then the
checked answer."""

import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import SessionLocal, get_db
from app.models import ChatThread
from app.tutor import logger
from app.tutor.pipeline import run_turn
from app.tutor.stage import suggest_stage

router = APIRouter(prefix="/api")


class ThreadCreate(BaseModel):
    lang: str = "en"


class TurnRequest(BaseModel):
    action: Literal["ask", "more_hints", "new_question"] = "ask"
    message: str = ""
    stage: str = "task"
    lang: str = "en"
    web: bool = False  # student turned on external web search for this turn


class StageRequest(BaseModel):
    text: str
    previous: str | None = None


def _thread_dict(t: ChatThread, with_messages: bool = False) -> dict:
    d = {
        "id": t.id, "title": t.title or "", "lang": t.lang, "tier": t.tier, "question_no": t.question_no,
        "updated_at": t.updated_at.isoformat(),
    }
    if with_messages:
        d["messages"] = [
            {
                "id": m.id, "role": m.role, "content": m.content, "stage": m.stage, "tier": m.tier,
                "question_no": m.question_no, "lang": m.lang, "created_at": m.created_at.isoformat(),
                "sources": json.loads(m.sources_json) if m.sources_json else [],
                "check": json.loads(m.check_json) if m.check_json else None,
                "web_sources": json.loads(m.web_json) if m.web_json else [],
            }
            for m in t.messages
        ]
    return d


@router.get("/threads")
def list_threads(db: Session = Depends(get_db)):
    return [_thread_dict(t) for t in db.query(ChatThread).order_by(ChatThread.updated_at.desc()).all()]


@router.post("/threads")
def create_thread(body: ThreadCreate, db: Session = Depends(get_db)):
    thread = ChatThread(lang=body.lang)
    db.add(thread)
    db.commit()
    return _thread_dict(thread, with_messages=True)


@router.get("/threads/{thread_id}")
def get_thread(thread_id: int, db: Session = Depends(get_db)):
    thread = db.get(ChatThread, thread_id)
    if not thread:
        raise HTTPException(404, "thread not found")
    return _thread_dict(thread, with_messages=True)


@router.post("/threads/{thread_id}/turn")
async def turn(thread_id: int, body: TurnRequest):
    # own session: the request-scoped one may close while the stream runs
    db = SessionLocal()
    thread = db.get(ChatThread, thread_id)
    if not thread:
        db.close()
        raise HTTPException(404, "thread not found")

    async def events():
        try:
            async for ev in run_turn(db, thread, body.action, body.message, body.stage, body.lang, body.web):
                name = ev.pop("event")
                yield f"event: {name}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
        except Exception as exc:  # noqa: BLE001 -- surface to the UI instead of a broken stream
            yield f"event: error\ndata: {json.dumps({'message': str(exc)})}\n\n"
        finally:
            db.close()
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@router.post("/stage/suggest")
def stage_suggest(body: StageRequest):
    return {"stage": suggest_stage(body.text, body.previous)}


@router.get("/logs/verify")
def logs_verify():
    ok, n, msg = logger.verify()
    return {"ok": ok, "records": n, "message": msg}


@router.get("/logs/export")
def logs_export(thread_id: int | None = None):
    records = logger.read_records(thread_id)
    body = "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + ("\n" if records else "")
    name = f"aita_log_thread{thread_id}.jsonl" if thread_id else "aita_log_all.jsonl"
    return PlainTextResponse(
        body, media_type="application/x-ndjson", headers={"Content-Disposition": f'attachment; filename="{name}"'}
    )
