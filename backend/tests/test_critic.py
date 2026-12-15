import asyncio

import pytest

from app.endpoint import EndpointUnavailable, judge_endpoint, llm_endpoint
from app.llm import LLMError
from app.tutor import critic
from app.tutor.prompts import TIER_RULES

SOURCES = [{"title": "Scoring", "section": "Metric", "text": "Score = 0.7*F1_TIoU + 0.3*F1_TEXT UNIQUE_SOURCE_TEXT"}]
KW = dict(question="why is my score low?", draft="Use GroupKFold.", tier=2, lang="en", sources=SOURCES,
          history=[{"role": "user", "content": "hi"}, {"role": "assistant", "content": "PREVIOUS_TA_REPLY_TEXT"}])


def run(coro):
    return asyncio.run(coro)


def fake_chat(calls, reply):
    async def _chat(messages, **kw):
        calls.append({"messages": messages, **kw})
        if isinstance(reply, Exception):
            raise reply
        return reply(kw) if callable(reply) else reply
    return _chat


def test_parse_enforces_verdict():
    # model says pass but lists an error -> rewrite
    c = critic.parse_critique('{"verdict": "pass", "leaks_solution": false, "technical_errors": ["zero_grad after backward"], '
                              '"tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "fix"}')
    assert c.verdict == "rewrite" and c.technical_errors == ["zero_grad after backward"]
    # model says rewrite but nothing wrong -> pass
    c = critic.parse_critique('text {"verdict": "rewrite", "leaks_solution": false, "technical_errors": [], '
                              '"tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""} end')
    assert c.verdict == "pass"
    for field in ('"leaks_solution": true', '"tier_violation": "tier 1 names the fix"', '"ungrounded": ["x"]', '"repeats_given": "true"'):
        assert critic.parse_critique("{" + field + "}").verdict == "rewrite"
    assert critic.parse_critique('{"technical_errors": "single string"}').technical_errors == ["single string"]
    assert critic.parse_critique("{}").to_dict()["verdict"] == "pass"


def test_critique_uses_judge_thinking_and_logs_reasoning(monkeypatch):
    calls = []
    monkeypatch.setattr(critic, "chat", fake_chat(calls, '{"leaks_solution": true, "notes": "too much"}'))
    c = run(critic.critique(**KW))
    assert c.verdict == "rewrite" and c.leaks_solution and c.notes == "too much"
    assert len(calls) == 1 and calls[0]["thinking"] is True and calls[0]["endpoint"] is judge_endpoint
    assert calls[0]["temperature"] == critic.settings.critic_temperature
    assert critic.critique_log(c)["verdict"] == "rewrite"


def test_fallback_to_llm_endpoint(monkeypatch):
    calls = []

    async def _chat(messages, **kw):
        calls.append(kw["endpoint"])
        if kw["endpoint"] is judge_endpoint:
            raise EndpointUnavailable("offline")
        return '{"leaks_solution": false}'

    monkeypatch.setattr(critic, "chat", _chat)
    c = run(critic.critique(**KW))
    assert c.verdict == "pass" and calls == [judge_endpoint, llm_endpoint]

    calls.clear()

    async def _chat2(messages, **kw):
        calls.append(kw["endpoint"])
        raise LLMError("boom")

    monkeypatch.setattr(critic, "chat", _chat2)
    assert run(critic.critique(**KW)) is None and calls == [judge_endpoint, llm_endpoint]


@pytest.mark.parametrize("raw", ["no json here", "{broken", ""])
def test_garbage_returns_none(monkeypatch, raw):
    monkeypatch.setattr(critic, "chat", fake_chat([], raw))
    assert run(critic.critique(**KW)) is None


def test_prompt_contents(monkeypatch):
    calls = []
    monkeypatch.setattr(critic, "chat", fake_chat(calls, "{}"))
    plan = {"avoid": ["AVOID_POINT_ONE"], "next_step": "NEXT_STEP_X", "tried": ["TRIED_Y"]}
    run(critic.critique(**{**KW, "plan": plan, "student_code": "optimizer.zero_grad()  # STUDENT_CODE"}))
    text = "\n".join(m["content"] for m in calls[0]["messages"])
    for needle in (TIER_RULES[2], "UNIQUE_SOURCE_TEXT", "[S1]", "AVOID_POINT_ONE", "NEXT_STEP_X", "STUDENT_CODE",
                   "PREVIOUS_TA_REPLY_TEXT", "Use GroupKFold.", "solar_panel", "0.7 * F1_TIoU", "bert-base-chinese",
                   "IoU >= 0.5", "train_groups", "2026/12/09", "complete or near-complete solution", "split across"):
        assert needle in text, needle
    assert TIER_RULES[1] not in text


def test_prompt_without_code_or_plan(monkeypatch):
    calls = []
    monkeypatch.setattr(critic, "chat", fake_chat(calls, "{}"))
    run(critic.critique(**{**KW, "sources": [], "history": []}))
    text = calls[0]["messages"][1]["content"]
    assert "pasted no code" in text and "first TA reply" in text and "no sources" in text


def test_rewrite_passes_notes_no_thinking_strips_think(monkeypatch):
    calls = []
    monkeypatch.setattr(critic, "chat", fake_chat(calls, "<think>hmm</think>Try a group split. What group size?"))
    c = critic.Critique(verdict="rewrite", leaks_solution=True, technical_errors=["wrong order"],
                        ungrounded=["invented file x.py"], notes="NOTES_FOR_REWRITER")
    out = run(critic.rewrite(question="q", draft="DRAFT_BODY", critique=c, tier=3, lang="zh-TW", sources=SOURCES,
                             plan={"avoid": ["AV"]}))
    assert out == "Try a group split. What group size?"
    call = calls[0]
    assert call["thinking"] is False and call["endpoint"] is judge_endpoint
    text = "\n".join(m["content"] for m in call["messages"])
    for needle in ("NOTES_FOR_REWRITER", "DRAFT_BODY", "wrong order", "invented file x.py", TIER_RULES[3],
                   "Traditional Chinese", "UNIQUE_SOURCE_TEXT", "NEVER just refuse", "AV"):
        assert needle in text, needle


def test_rewrite_fallback_and_failure(monkeypatch):
    seen = []

    async def _chat(messages, **kw):
        seen.append(kw["endpoint"])
        if kw["endpoint"] is judge_endpoint:
            raise LLMError("down")
        return "ok reply?"

    monkeypatch.setattr(critic, "chat", _chat)
    c = critic.Critique(verdict="rewrite", repeats_given=True)
    kw = dict(question="q", draft="d", critique=c, tier=1, lang="en", sources=[])
    assert run(critic.rewrite(**kw)) == "ok reply?" and seen == [judge_endpoint, llm_endpoint]
    monkeypatch.setattr(critic, "chat", fake_chat([], LLMError("x")))
    assert run(critic.rewrite(**kw)) is None
    monkeypatch.setattr(critic, "chat", fake_chat([], "   "))
    assert run(critic.rewrite(**kw)) is None


def test_settings_defaults():
    from app.config import Settings

    s = critic.settings
    # declared default is on (the test env turns it off via AITA_CRITIC_ENABLED)
    assert Settings.model_fields["critic_enabled"].default is True
    assert s.critic_max_tokens > 0 and s.rewrite_max_tokens > 0
