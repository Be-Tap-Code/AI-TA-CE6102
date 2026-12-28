"""One tutor turn: tier (code) -> RAG -> Qwen + prompt -> output check -> log.

Yields events for the SSE router: state, sources, retry, answer, error.
The reply is shown only after it passed the output check; a blocked draft
is sent back to Qwen to be rewritten as a hint (up to check_max_retries),
and as a last resort the code is stripped.
"""

import json
import re
import time
import unicodedata
from collections.abc import AsyncIterator
from datetime import datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.kb.retrieve import retrieve
from app.llm import LLMError, chat, last_reasoning
from app.models import ChatMessage, ChatThread
from app.tutor import critic, logger
from app.tutor.analyzer import analyze_turn, has_code, wants_full_solution
from app.tutor.output_check import check_reply, has_simplified, redo_instruction, strip_code, to_traditional
from app.tutor.prompts import build_messages
from app.tutor.stage import STAGES
from app.tutor.tiers import Action, decide_state, next_state
from app.web import search as websearch

MORE_HINTS_TEXT = {
    "vi": "(Em vẫn chưa làm được — cho em thêm gợi ý.)",
    "en": "(I'm still stuck — more hints, please.)",
    "zh-TW": "（我還是卡住了——請再給我一些提示。）",
}
LANGS = ("vi", "en", "zh-TW")
WEB_FOOTER = {
    "vi": "**Nguồn bên ngoài** (web, không chính thức — em hãy tự mở link để kiểm tra lại):",
    "en": "**External sources** (web, unofficial — please open the links and verify them yourself):",
    "zh-TW": "**外部來源**（網路資料，非官方——請自行點開連結查證）：",
}
WEB_FOOTER_UNUSED = {
    "vi": "**Kết quả web đã cung cấp cho TA** (nguồn bên ngoài, không chính thức — em hãy tự mở link kiểm tra lại):",
    "en": "**Web results given to the TA** (external, unofficial — please open the links and verify them yourself):",
    "zh-TW": "**提供給助教的網路結果**（外部、非官方來源——請自行點開連結查證）：",
}
_W_CITE = re.compile(r"\[W(\d+)\]")


def _with_web_footer(reply: str, web_sources: list[dict], lang: str) -> str:
    """Appends the links of the external sources the reply cites, or, if it cites none, all results
    under a "not used directly" heading, so a web-based turn always shows where things came from."""
    if not web_sources:
        return reply
    cited = sorted({int(n) for n in _W_CITE.findall(reply) if 0 < int(n) <= len(web_sources)})
    picked = cited or list(range(1, len(web_sources) + 1))
    heading = (WEB_FOOTER if cited else WEB_FOOTER_UNUSED)[lang]
    lines = [f"- [W{i}] [{web_sources[i - 1]['title']}]({web_sources[i - 1]['url']})" for i in picked]
    return f"{reply}\n\n---\n{heading}\n" + "\n".join(lines)


_SPEAKER_PREFIX = re.compile(r"^\s*(\*\*)?(AI CUP TA|TA|助教|Trợ giảng)(\*\*)?\s*[:：]\s*", re.I)


_GREETING = re.compile(
    r"^\s*(?:(?:xin\s+)?chào(?:\s+(?:em|bạn|các em))?|hi|hello|hey|你好|您好|嗨|哈囉)(?:\s+(?:there|again))?\s*[!！,，.。~]+\s*",
    re.I,
)
# Student asks to look something up online / for the latest news (diacritics folded, lower-case).
_WEB_INTENT = re.compile(
    r"tim tren mang|len mang|tren mang|tim tren web|search (?:the )?web|search online|look (?:it )?up online|google"
    r"|tra cuu|cap nhat moi|update moi|co update|moi nhat|tin moi|latest|recent (?:news|update)|any update"
    r"|thong bao|\bannouncements?\b|\bnews\b"
    r"|上網|網路上|網上|搜尋|最新|更新|公告"
)
_SHORT_REPLIES = {
    "yes", "no", "ok", "okay", "sure", "yeah", "yep", "nope", "please", "go on", "continue",
    "co", "em co", "vang", "da", "dạ", "khong", "em khong", "uh", "ừ", "u", "duoc", "duoc a", "em muon", "muon",
    "好", "好的", "是", "是的", "對", "不", "不要", "要", "有", "不用", "可以",
}
WEB_CONTEXT = "AI CUP 2026 solar panel defect detection"
_S_CITE = re.compile(r"\[S(\d+)\]")


def is_short_reply(message: str) -> bool:
    """A yes/no/ok-style answer to the TA's previous question (<= 4 words or a known short reply)."""
    text = message.strip().strip("!！.。?？~ ")
    if not text:
        return False
    folded = _fold(text)
    if folded in _SHORT_REPLIES or text.lower() in _SHORT_REPLIES:
        return True
    if re.search(r"[\u4e00-\u9fff]", text):
        return len(text) <= 4
    return len(text.split()) <= 4


def _sanitize_citations(reply: str, n_sources: int, n_web: int) -> tuple[str, list[str]]:
    """Removes [S#]/[W#] markers that point to no provided source; returns (reply, removed markers)."""
    removed: list[str] = []

    def drop(limit: int):
        def fn(m: re.Match) -> str:
            if 0 < int(m.group(1)) <= limit:
                return m.group(0)
            removed.append(m.group(0))
            return ""

        return fn

    out = _S_CITE.sub(drop(n_sources), reply)
    out = _W_CITE.sub(drop(n_web), out)
    if removed:
        out = re.sub(r"[ \t]{2,}", " ", out)
        out = re.sub(r"[ \t]+([.,;:!?。，；：！？])", r"\1", out)
    return out, removed


def _web_query(analysis_query: str | None, query: str) -> str:
    """The analyzer's query, else the message with the competition context (never the raw message alone)."""
    if analysis_query and analysis_query.strip():
        return analysis_query.strip()
    return f"{WEB_CONTEXT} {' '.join(query.split())[:120]}"


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def wants_web(message: str) -> bool:
    return bool(_WEB_INTENT.search(_fold(message)))


def _clean(reply: str, strip_greeting: bool = False) -> str:
    """Drops a speaker label the model copies from the example dialogues, and a
    leading greeting after the first reply of a conversation (Qwen greets every turn)."""
    reply = _SPEAKER_PREFIX.sub("", reply, count=1).strip()
    if strip_greeting:
        stripped = _GREETING.sub("", reply, count=1).strip()
        if stripped:
            reply = stripped[0].upper() + stripped[1:]
    return reply


def _history(thread: ChatThread) -> list[dict]:
    msgs = thread.messages[-settings.history_turns * 2 :]
    return [{"role": m.role, "content": m.content} for m in msgs]


def _previous_reply(thread: ChatThread, question_no: int) -> str | None:
    for m in reversed(thread.messages):
        if m.role == "assistant" and m.question_no == question_no:
            return m.content
    return None


def _last_student_message(thread: ChatThread) -> str | None:
    for m in reversed(thread.messages):
        if m.role == "user" and not m.content.startswith(("(", "（")):
            return m.content
    return None


def _last_assistant_reply(thread: ChatThread) -> str | None:
    for m in reversed(thread.messages):
        if m.role == "assistant":
            return m.content.split("\n\n---\n", 1)[0][:400]
    return None


def _recent_turns(thread: ChatThread, question_no: int, limit: int = 6) -> list[dict]:
    """The last few turns (student + TA) of the current question, for the planner."""
    msgs = [m for m in thread.messages if m.question_no == question_no]
    return [{"role": m.role, "content": m.content} for m in msgs[-limit:]]


def _retrieval_query(thread: ChatThread, question_no: int, message: str, action: Action) -> str:
    """'More hints' carries no new text: search with the student's last real
    message of the same question."""
    if action != "more_hints":
        return message
    for m in reversed(thread.messages):
        if m.role == "user" and m.question_no == question_no and not m.content.startswith(("(", "（")):
            return m.content
    return message


def _question_first_message(thread: ChatThread, question_no: int) -> str | None:
    for m in thread.messages:
        if m.role == "user" and m.question_no == question_no and not m.content.startswith(("(", "（")):
            return m.content
    return None


def code_rule_note(result) -> str:
    """What the rewriter must change so the code checks pass (code has the last word)."""
    if result.limit == 0:
        return f"the draft has {result.code_lines} code lines but this hint level allows no code at all: explain in words only"
    too_long = result.code_lines > result.limit
    note = (f"the draft has {result.code_lines} code lines but at most {result.limit} are allowed at this hint level"
            if too_long else "")
    if result.has_definition:  # may be the only problem: the line count can be within the limit
        note += ("; it also writes" if too_long else "the draft writes") + (
            " a complete class or function. Do not write any `class` or `def` line")
        if not too_long:
            note += f" (and keep at most {result.limit} code lines)"
    return note + (". Keep ONE short example of plain statements for a single step (for example reading one "
                   "label file), with a TODO where the student continues")


def blocked_attempts(attempts: list[dict]) -> list[dict]:
    """Drafts that were not shown: failed the code checks, or were replaced by the critic's rewrite."""
    out = []
    for i, a in enumerate(attempts, 1):
        if a.get("replaced_by") == "rewriter":
            same = next((b for b in reversed(out) if b["draft"] == a["draft"]), None)
            if same is not None:  # the draft that failed the output check went to the rewriter: list it once
                same["then_rewritten_by_critic"] = a.get("critic_issues")
                continue
            out.append({"attempt": i, "blocked_by": "critic", "issues": a.get("critic_issues"), "draft": a["draft"]})
        elif not a["passed"]:
            out.append({"attempt": i, "blocked_by": "output_check", "reasons": a["reasons"],
                        "code_lines": a.get("code_lines"), "draft": a["draft"]})
    return out


def info_bar(*, started: float, tier: int, decision, action: str, analysis, thinking: bool, attempts: list[dict],
             critic_info: dict | None, sources: list[dict], degraded: str | None) -> dict:
    """What the info bar under each answer shows (also saved with the message and in the log):
    hint tier and why, output check, judge, response time, model and the [S#] sources with scores."""
    crit = (critic_info or {}).get("critique") or {}
    return {
        "elapsed_s": round(time.perf_counter() - started, 1),
        "model": settings.model_label,
        "provider": settings.provider,
        "thinking": thinking,
        "tier": tier,
        # why the tier is what it is: stuck_no_progress / new_problem (auto), or the button pressed
        "tier_reason": decision.reason if decision.auto else {"more_hints": "button", "new_question": "new_question"}.get(action, ""),
        "stuck": bool(analysis and analysis.stuck),
        "progress": bool(analysis and analysis.progress),
        "check_blocked": sum(1 for a in attempts if not a["passed"] and a.get("replaced_by") != "rewriter"),
        "regenerations": max(0, len(attempts) - 1),
        # pass | rewrite | None (off or unreachable); "rewrite" also when the output check sent the draft
        # to the rewriter after the judge said pass, so the bar never shows "pass" over a rewritten reply
        "critic": ("rewrite" if critic_info and critic_info.get("rewritten") else crit.get("verdict")) if critic_info else None,
        "forced_by_output_check": bool(critic_info and critic_info.get("forced_by_output_check")),
        "critic_rewritten": bool(critic_info and critic_info.get("rewritten")),
        "sources": [
            {"n": i, "title": s["title"], "section": s.get("section"), "page": s.get("page"),
             "score": s.get("score"), "score_kind": s.get("score_kind"), "cosine": s.get("cosine")}
            for i, s in enumerate(sources, 1)
        ],
        "retrieval_degraded": degraded,
    }


async def run_turn(
    db: Session, thread: ChatThread, action: Action, message: str, stage: str, lang: str, web: bool = False
) -> AsyncIterator[dict]:
    started = time.perf_counter()  # for the info bar (response time of the whole turn)
    lang = lang if lang in LANGS else "en"
    stage = stage if stage in STAGES else "task"
    message = (message or "").strip()
    typed = bool(message)  # "More hints" with no text of its own gets a placeholder message below
    if action == "more_hints" and not message:
        message = MORE_HINTS_TEXT[lang]
    if not message:
        yield {"event": "error", "message": "empty message"}
        return

    tier, question_no = next_state(thread.tier, thread.question_no, action)
    if not thread.messages:  # the first message of a thread is question 1, whatever the action
        tier, question_no = 1, thread.question_no
    button_tier, button_qno = tier, question_no
    history = _history(thread) if action != "new_question" else []
    greeted = any(m.role == "assistant" for m in thread.messages)  # greet only in the first reply
    prev_student = _last_student_message(thread)  # before this turn is stored
    prev_reply = _last_assistant_reply(thread)
    recent = _recent_turns(thread, question_no) if action != "new_question" else []
    query = _retrieval_query(thread, question_no, message, action)
    if action == "ask" and prev_student and prev_reply and is_short_reply(message):
        query = f"{prev_student} {message}"  # a yes/no answers the TA's question: keep the topic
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

    retrieval = await retrieve(db, query)
    sources = retrieval["sources"]
    yield {
        "event": "sources",
        "degraded": retrieval["degraded"],
        "sources": [{k: s[k] for k in ("chunk_id", "title", "source", "section", "page", "score")} | {"text": s["text"][:600]} for s in sources],
    }

    # Turn analysis (LLM): kind of question, whether it needs the web, a web query, ...
    # "More hints" has no text of its own, so the analyzer sees the original question.
    analysis = await analyze_turn(
        query, prev_student, sources, web_requested=web, previous_reply=prev_reply, recent=recent
    )

    # Tier policy: buttons as before; a plain "ask" may escalate (stuck, no progress) or start a new question
    # (different problem) from the planner. Only after the first assistant reply of the thread.
    # (thread.tier / question_no already hold the button result: decide from it, "ask" only, never twice)
    # (settings.auto_tier_enabled off: decide_state ignores the plan, buttons only like the Stage 1 BASIC TA)
    decision = decide_state(
        button_tier, button_qno, "ask", analysis if (action == "ask" and prev_reply) else None
    )
    if decision.auto:
        tier, question_no = decision.tier, decision.question_no
        user_msg.tier, user_msg.question_no = tier, question_no
        thread.tier, thread.question_no = tier, question_no
        db.commit()
        if decision.reason == "new_problem":
            history, recent = [], []
        yield {"event": "state", "tier": tier, "question_no": question_no, "stage": stage, "auto": True,
               "reason": decision.reason}
    tier_policy = decision.to_dict() | {"button_tier": button_tier, "button_question_no": button_qno}
    first_msg = _question_first_message(thread, question_no) if action in ("more_hints", "ask") else None
    # debugging protocol: on when this message has code, and stays on for the whole question
    debug_code = has_code(message) or bool(first_msg and has_code(first_msg))
    logger.append_turn({
        "thread_id": thread.id, "message_id": user_msg.id, "question_no": question_no, "role": "user",
        "action": action, "stage": stage, "tier": tier, "lang": lang, "content": message, "web": web,
    })
    best = retrieval.get("best_score")
    best_cos = retrieval.get("best_cosine")
    kb_lacks = (
        best is not None and best < settings.web_suggest_below
        and (best_cos or 0.0) < settings.web_suggest_cosine_below
    ) or (  # no reranker (local Ollama mode): the bge-m3 cosine alone decides
        best is None and not settings.rerank_enabled and best_cos is not None
        and best_cos < settings.web_suggest_cosine_below
    )
    # LLM judgement first; an explicit "search online / latest news" request always counts
    # (precise keywords), and without an analysis the KB-score signal stands in for the LLM.
    needs_web = (analysis.needs_web if analysis else kb_lacks) or wants_web(message)
    suggest_web = not web and websearch.available() and needs_web

    # External web context only when the student turned it on.
    web_sources: list[dict] = []
    web_error = None
    if web:
        try:
            web_sources = await websearch.web_search(_web_query(analysis and analysis.web_query, query))
        except websearch.WebSearchError as exc:
            web_error = str(exc)
            yield {"event": "web_error", "message": web_error}
        yield {"event": "web_sources", "sources": web_sources}
    # On "More hints" the analyzer saw the question's first message, so a full-solution request stays
    # known and the prompt keeps "only the next single step" on the later tiers too. The decline itself
    # is said once: a bare "More hints" is not a new request (seen on qwen3:8b: every tier started with
    # the same "I will not write it" line); a new full-solution request typed with it is declined again.
    full_solution = bool(analysis and analysis.wants_full_solution) or wants_full_solution(message) or (
        action == "more_hints" and wants_full_solution(query)
    )
    if action == "more_hints":
        require_decline = typed and wants_full_solution(message)
    else:
        require_decline = full_solution
    check = lambda text: check_reply(  # noqa: E731
        text, tier, previous=previous, require_example=more, require_web_cite=bool(web_sources), lang=lang,
        kind=analysis.kind if analysis else None, debug_code=debug_code, require_decline=require_decline,
    )

    # Built-in reasoning (Qwen3 thinking) for problem-solving turns; facts/chitchat stay fast.
    mode = settings.tutor_thinking
    thinking = mode == "on" or (
        mode == "auto" and ((analysis is not None and analysis.kind == "solve") or debug_code)
    )
    if thinking:
        yield {"event": "thinking"}

    more = action == "more_hints"
    # repeat check on every turn of the same question (not a new one); the web footer is not part of the reply
    previous = _previous_reply(thread, question_no) if action in ("more_hints", "ask") else None
    if previous:
        previous = previous.split("\n\n---\n", 1)[0]
    messages = build_messages(
        question=message, history=history, sources=sources, tier=tier, stage=stage, lang=lang, more_hints=more,
        web_sources=web_sources, factual=analysis is not None and analysis.kind == "fact",
        debug_code=debug_code, wants_full_solution=full_solution, decline=require_decline,
        plan=analysis if settings.turn_plan_enabled else None,  # off: the fixed tier templates only
    )
    attempts: list[dict] = []
    try:
        last_reasoning.set(None)
        draft = _clean(await chat(messages, thinking=thinking), greeted)
        reasoning = last_reasoning.get()
        result = check(draft)
        attempts.append({"passed": result.passed, "reasons": result.reasons, "code_lines": result.code_lines, "draft": draft})
        retries = 0
        while not result.passed and retries < settings.check_max_retries:
            retries += 1
            yield {"event": "retry", "attempt": retries, "reasons": result.reasons}
            redo = messages + [
                {"role": "assistant", "content": draft},
                {"role": "user", "content": redo_instruction(result, lang)},
            ]
            draft = _clean(await chat(redo, temperature=0.2), greeted)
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

    # ADVANCED: content-aware critic (judge = Qwen instance #2, thinking) and rewriter. The rewrite must
    # pass the deterministic code checks too, otherwise the checked draft is kept: code has the last word.
    critic_info = None
    kind = analysis.kind if analysis else None  # fact / chitchat: the hint tiers do not apply (judge + rewriter)
    if settings.critic_enabled:
        yield {"event": "critic"}
        crit = await critic.critique(
            question=query, draft=draft, tier=tier, lang=lang, sources=sources, history=history,
            plan=analysis.to_dict() if analysis else None,
            student_code=(first_msg or message) if debug_code else None, kind=kind,
        )
        critic_info = {"critique": critic.critique_log(crit), "rewritten": False}
        if crit is not None and not result.passed and result.code_problem:
            # the retries did not fix the code rules: hand them to the rewriter explicitly, otherwise it
            # keeps the class/def it was given and its rewrite is rejected too (seen on qwen3:8b, tier 3).
            # Judge unreachable (crit None): no rewrite call, the code is stripped below.
            critic_info["judge_verdict"] = crit.verdict
            crit.verdict = "rewrite"
            crit.tier_violation = "; ".join(filter(None, [crit.tier_violation, code_rule_note(result)]))
            critic_info["critique"] = critic.critique_log(crit)  # the log and the info bar show the forced verdict
            critic_info["forced_by_output_check"] = result.reasons
        if crit is not None and crit.needs_rewrite:
            yield {"event": "rewrite", "issues": crit.to_dict()}
            new = await critic.rewrite(
                question=query, draft=draft, critique=crit, tier=tier, lang=lang, sources=sources,
                plan=analysis.to_dict() if analysis else None, kind=kind,
            )
            # fact turn: the answer must survive the rewrite (audit C01: a correct score-formula answer was
            # replaced by an unrelated question). A rewrite forced by the code checks is not guarded.
            guard = None if critic_info.get("forced_by_output_check") else (
                critic.rewrite_drops_fact_answer(draft, new, crit, kind) if new else None)
            if guard:
                critic_info["rewrite_rejected"] = [guard]
                new = None
            if new:
                new = _clean(new, greeted)
                new_result = check(new)
                if new_result.passed or not new_result.code_problem:
                    attempts.append({"passed": new_result.passed, "reasons": new_result.reasons,
                                     "code_lines": new_result.code_lines, "draft": draft, "replaced_by": "rewriter",
                                     "critic_issues": crit.to_dict()})
                    draft, result = new, new_result
                    critic_info["rewritten"] = True
                    critic_info["rewrite_reasoning"] = (critic.last_rewrite_reasoning.get() or "")[:2000] or None
                else:
                    critic_info["rewrite_rejected"] = new_result.reasons

    # last resort: strip code only for a code-rule violation; a pedagogy-only miss keeps the last draft
    fallback = not result.passed and result.code_problem
    text = strip_code(draft, lang) if fallback else draft
    simplified_fixed = lang == "zh-TW" and has_simplified(text)  # survived the retries: map deterministically
    if simplified_fixed:
        text = to_traditional(text)
    body, removed_citations = _sanitize_citations(text, len(sources), len(web_sources))
    final = _with_web_footer(body, web_sources, lang)
    check_info = {
        "passed_first_try": attempts[0]["passed"],
        "final": result.to_dict(),
        "regenerations": len(attempts) - 1,
        "fallback_stripped": fallback,
        "simplified_fixed": simplified_fixed,
        "auto_escalated": decision.auto and decision.reason == "stuck_no_progress",
        "critic_verdict": (critic_info or {}).get("critique", {}) and critic_info["critique"].get("verdict"),
        "critic_rewritten": bool(critic_info and critic_info["rewritten"]),
    }
    check_info["info"] = info_bar(
        started=started, tier=tier, decision=decision, action=action, analysis=analysis, thinking=thinking,
        attempts=attempts, critic_info=critic_info, sources=sources, degraded=retrieval["degraded"],
    )
    assistant = ChatMessage(
        thread_id=thread.id, role="assistant", content=final, stage=stage, tier=tier, question_no=question_no,
        lang=lang, sources_json=json.dumps(sources, ensure_ascii=False), check_json=json.dumps(check_info),
        web_json=json.dumps(web_sources, ensure_ascii=False) if web_sources else None,
    )
    db.add(assistant)
    db.commit()
    logger.append_turn({
        "thread_id": thread.id, "message_id": assistant.id, "question_no": question_no, "role": "assistant",
        "stage": stage, "tier": tier, "lang": lang, "content": final,
        "sources": [s["chunk_id"] for s in sources], "retrieval_degraded": retrieval["degraded"],
        "check": check_info,
        "blocked_drafts": list(dict.fromkeys(a["draft"] for a in attempts if not a["passed"])),
        # every draft the student never saw, with WHY it was not shown (output check or critic)
        "blocked_attempts": blocked_attempts(attempts),
        "web": web, "web_urls": [w["url"] for w in web_sources], "web_error": web_error,
        "removed_citations": removed_citations, "kb_best_score": best, "suggested_web": suggest_web,
        "analysis": analysis.to_dict() if analysis else None, "tier_policy": tier_policy, "thinking": thinking, "debug_code": debug_code,
        "reasoning": (reasoning or "")[:4000] or None,  # model's hidden reasoning, never shown to the student
        "critic": critic_info,
    })
    yield {
        "event": "answer", "message_id": assistant.id, "content": final, "check": check_info, "tier": tier,
        "web_sources": web_sources, "suggest_web": suggest_web, "info": check_info["info"],
    }
