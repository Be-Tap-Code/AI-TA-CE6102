"""Planner (extended TurnAnalysis) parsing and the pure tier policy."""

import asyncio

import pytest

from app.tutor import analyzer
from app.tutor.analyzer import TurnAnalysis
from app.tutor.prompts import build_messages
from app.tutor.tiers import decide_state, next_state


def _plan(**kw):
    base = dict(kind="solve", needs_web=False, web_query="", same_problem=True, tried=[])
    return TurnAnalysis(**(base | kw))


def _run(monkeypatch, reply, **kw):
    seen = {}

    async def fake_chat(messages, **k):
        seen["prompt"] = messages[0]["content"]
        seen["kw"] = k
        return reply

    monkeypatch.setattr(analyzer, "chat", fake_chat)
    return asyncio.run(analyzer.analyze_turn("still not working", "prev", [], **kw)), seen


def test_planner_parses_new_fields(monkeypatch):
    reply = (
        '{"kind": "solve", "needs_web": false, "web_query": "", "same_problem": true, "stuck": true, "progress": false,'
        ' "student_idea": "the split leaks", "tried": ["group split", "lower lr"], "next_step": "check val groups",'
        ' "avoid": ["class balance"], "wants_full_solution": false}'
    )
    recent = [
        {"role": "user", "content": "my val is bad"},
        {"role": "assistant", "content": "Look at balance.\n\n---\nWEBFOOTER"},
    ]
    r, seen = _run(monkeypatch, reply, recent=recent)
    assert r.stuck is True and r.progress is False and r.student_idea == "the split leaks"
    assert r.tried == ["group split", "lower lr"] and r.next_step == "check val groups" and r.avoid == ["class balance"]
    assert seen["kw"]["temperature"] == 0.0 and not seen["kw"].get("thinking")
    assert "Student: my val is bad" in seen["prompt"] and "TA: Look at balance." in seen["prompt"]
    assert "WEBFOOTER" not in seen["prompt"]
    assert set(r.to_dict()) >= {"stuck", "progress", "student_idea", "tried", "next_step", "avoid"}


def test_planner_defaults_and_legacy_tried(monkeypatch):
    reply = '{"kind": "fact", "needs_web": false, "same_problem": true, "tried": "ran it twice", "avoid": null}'
    r, _ = _run(monkeypatch, reply)
    assert (r.stuck, r.progress, r.student_idea, r.next_step, r.avoid) == (False, False, "", "", [])
    assert r.tried == ["ran it twice"]
    assert TurnAnalysis("solve", False, "", False, "").tried == []  # old positional construction still works
    assert _plan(tried="x").tried == ["x"]


def test_planner_unparsable_returns_none(monkeypatch):
    r, _ = _run(monkeypatch, "no json at all")
    assert r is None


def test_planner_failure_returns_none(monkeypatch):
    from app.llm import LLMError

    async def boom(*_a, **_k):
        raise LLMError("down")

    monkeypatch.setattr(analyzer, "chat", boom)
    assert asyncio.run(analyzer.analyze_turn("x", None, [])) is None


@pytest.mark.parametrize("action,tier,qno,expected", [
    ("ask", 2, 3, (2, 3)), ("more_hints", 1, 3, (2, 3)), ("more_hints", 3, 3, (3, 3)), ("new_question", 3, 3, (1, 4)),
])
def test_buttons_unchanged_even_with_a_plan(action, tier, qno, expected):
    assert next_state(tier, qno, action) == expected
    if action != "ask":
        assert next_state(tier, qno, action, _plan(stuck=True)) == expected
        assert next_state(tier, qno, action, _plan(same_problem=False)) == expected


@pytest.mark.parametrize("tier,plan,expected,auto,reason", [
    (1, _plan(stuck=True), (2, 5), True, "stuck_no_progress"),
    (2, _plan(stuck=True), (3, 5), True, "stuck_no_progress"),
    (3, _plan(stuck=True), (3, 5), False, "at_max_tier"),
    (1, _plan(stuck=True, progress=True), (1, 5), False, "progress"),
    (2, _plan(stuck=False), (2, 5), False, ""),
    (2, _plan(same_problem=False, stuck=True), (1, 6), True, "new_problem"),
    (3, _plan(same_problem=False), (1, 6), True, "new_problem"),
    (2, _plan(kind="chitchat", same_problem=False, stuck=True), (2, 5), False, ""),
])
def test_auto_policy_for_ask(tier, plan, expected, auto, reason):
    d = decide_state(tier, 5, "ask", plan)
    assert (d.tier, d.question_no) == expected and d.auto is auto and d.reason == reason
    assert next_state(tier, 5, "ask", plan) == expected
    assert d.to_dict()["auto_escalated"] is auto


def test_no_plan_means_unchanged():
    assert decide_state(2, 5, "ask", None) == decide_state(2, 5, "ask") and next_state(2, 5, "ask") == (2, 5)


def _user(plan):
    return build_messages(question="q", history=[], sources=[], tier=2, stage="data", lang="en", plan=plan)[-1]["content"]


def test_turn_plan_block_and_reminder_last():
    plan = _plan(stuck=True, student_idea="the split leaks", tried=["group split"], next_step="count groups in val",
                 avoid=["class balance"])
    u = _user(plan)
    assert "TURN PLAN" in u and "the split leaks" in u and "group split" in u
    assert "count groups in val" in u and "class balance" in u and "still stuck" in u
    assert u.rstrip().endswith("Reply in English.") and u.index("TURN PLAN") < u.index("Reply in English.")
    system = build_messages(question="q", history=[], sources=[], tier=2, stage="d", lang="en", plan=plan)[0]["content"]
    assert "TIER 2" in system


def test_turn_plan_absent_or_empty():
    assert "TURN PLAN" not in _user(None)
    assert "TURN PLAN" not in _user(_plan())


def test_auto_tier_off_ignores_the_plan(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "auto_tier_enabled", False)
    for plan in (_plan(stuck=True), _plan(same_problem=False), _plan(stuck=True, progress=True)):
        d = decide_state(2, 5, "ask", plan)
        assert (d.tier, d.question_no, d.auto) == (2, 5, False)
    assert next_state(2, 5, "more_hints", _plan(stuck=True)) == (3, 5)  # buttons still work
    assert next_state(2, 5, "new_question") == (1, 6)
