"""One tutor turn: tier (code) -> RAG -> Qwen + prompt -> output check -> log.

Yields events for the SSE router: state, sources, retry, answer, error.
The reply is shown only after it passed the output check; a blocked draft
is sent back to Qwen to be rewritten as a hint (up to check_max_retries),
and as a last resort the code is stripped.
"""

import json
import re
from collections.abc import AsyncIterator
from datetime import datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.kb.retrieve import retrieve
from app.llm import LLMError, chat
from app.models import ChatMessage, ChatThread
from app.tutor import logger
from app.tutor.output_check import check_reply, redo_instruction, strip_code
from app.tutor.prompts import build_messages
from app.tutor.stage import STAGES
from app.tutor.tiers import Action, next_state

MORE_HINTS_TEXT = {
    "vi": "(Em vẫn chưa làm được — cho em thêm gợi ý.)",
    "en": "(I'm still stuck — more hints, please.)",
    "zh-TW": "（我還是卡住了——請再給我一些提示。）",
}
LANGS = ("vi", "en", "zh-TW")


_SPEAKER_PREFIX = re.compile(r"^\s*(\*\*)?(AI CUP TA|TA|助教|Trợ giảng)(\*\*)?\s*[:：]\s*", re.I)


def _clean(reply: str) -> str:
    """Drops a speaker label the model copies from the example dialogues."""
    return _SPEAKER_PREFIX.sub("", reply, count=1).strip()


def _history(thread: ChatThread) -> list[dict]:
    msgs = thread.messages[-settings.history_turns * 2 :]
    return [{"role": m.role, "content": m.content} for m in msgs]


def _previous_reply(thread: ChatThread, question_no: int) -> str | None:
    for m in reversed(thread.messages):
        if m.role == "assistant" and m.question_no == question_no:
            return m.content
    return None


def _retrieval_query(thread: ChatThread, question_no: int, message: str, action: Action) -> str:
    """'More hints' carries no new text: search with the student's last real
    message of the same question."""
    if action != "more_hints":
        return message
    for m in reversed(thread.messages):
        if m.role == "user" and m.question_no == question_no and not m.content.startswith(("(", "（")):
            return m.content
    return message


async def run_turn(
    db: Session, thread: ChatThread, action: Action, message: str, stage: str, lang: str
) -> AsyncIterator[dict]:
    lang = lang if lang in LANGS else "vi"
    stage = stage if stage in STAGES else "task"
    message = (message or "").strip()
    if action == "more_hints" and not message:
        message = MORE_HINTS_TEXT[lang]
    if not message:
        yield {"event": "error", "message": "empty message"}
        return

    tier, question_no = next_state(thread.tier, thread.question_no, action)
    if not thread.messages:  # the first message of a thread is question 1, whatever the action
        tier, question_no = 1, thread.question_no
    history = _history(thread) if action != "new_question" else []
    query = _retrieval_query(thread, question_no, message, action)
    yield {"event": "state", "tier": tier, "question_no": question_no, "stage": stage}

    user_msg = ChatMessage(
        thread_id=thread.id, role="user", content=message, stage=stage, tier=tier,
        question_no=question_no, lang=lang,
    )
    db.add(user_msg)
    thread.tier, thread.question_no, thread.lang = tier, question_no, lang
    thread.updated_at = datetime.utcnow()
    if not thread.title:
        thread.title = message[:60]
    db.commit()
    logger.append_turn({
        "thread_id": thread.id, "message_id": user_msg.id, "question_no": question_no, "role": "user",
        "action": action, "stage": stage, "tier": tier, "lang": lang, "content": message,
    })

    retrieval = await retrieve(db, query)
    sources = retrieval["sources"]
    yield {
        "event": "sources",
        "degraded": retrieval["degraded"],
        "sources": [{k: s[k] for k in ("chunk_id", "title", "source", "section", "page", "score")} | {"text": s["text"][:600]} for s in sources],
    }

    more = action == "more_hints"
    previous = _previous_reply(thread, question_no) if more else None
    check = lambda text: check_reply(text, tier, previous=previous, require_example=more)  # noqa: E731
    messages = build_messages(
        question=message, history=history, sources=sources, tier=tier, stage=stage, lang=lang, more_hints=more
    )
    attempts: list[dict] = []
    try:
        draft = _clean(await chat(messages))
        result = check(draft)
        attempts.append({"passed": result.passed, "reasons": result.reasons, "code_lines": result.code_lines, "draft": draft})
        retries = 0
        while not result.passed and retries < settings.check_max_retries:
            retries += 1
            yield {"event": "retry", "attempt": retries, "reasons": result.reasons}
            redo = messages + [
                {"role": "assistant", "content": draft},
                {"role": "user", "content": redo_instruction(result)},
            ]
            draft = _clean(await chat(redo, temperature=0.2))
            result = check(draft)
            attempts.append({"passed": result.passed, "reasons": result.reasons, "code_lines": result.code_lines, "draft": draft})
    except LLMError as exc:
        db.rollback()
        logger.append_turn({
            "thread_id": thread.id, "question_no": question_no, "role": "system", "stage": stage, "tier": tier,
            "lang": lang, "content": f"LLM error: {exc}",
        })
        yield {"event": "error", "message": str(exc)}
        return

    # last resort: strip code only for a code-rule violation; a pedagogy-only miss keeps the last draft
    fallback = not result.passed and result.code_problem
    final = strip_code(draft, lang) if fallback else draft
    check_info = {
        "passed_first_try": attempts[0]["passed"],
        "final": result.to_dict(),
        "regenerations": len(attempts) - 1,
        "fallback_stripped": fallback,
    }
    assistant = ChatMessage(
        thread_id=thread.id, role="assistant", content=final, stage=stage, tier=tier, question_no=question_no,
        lang=lang, sources_json=json.dumps(sources, ensure_ascii=False), check_json=json.dumps(check_info),
    )
    db.add(assistant)
    db.commit()
    logger.append_turn({
        "thread_id": thread.id, "message_id": assistant.id, "question_no": question_no, "role": "assistant",
        "stage": stage, "tier": tier, "lang": lang, "content": final,
        "sources": [s["chunk_id"] for s in sources], "retrieval_degraded": retrieval["degraded"],
        "check": check_info,
        "blocked_drafts": [a["draft"] for a in attempts if not a["passed"]],
    })
    yield {"event": "answer", "message_id": assistant.id, "content": final, "check": check_info, "tier": tier}
