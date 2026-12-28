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
    for needle in (critic.JUDGE_TIER_RULES[2], "UNIQUE_SOURCE_TEXT", "[S1]", "AVOID_POINT_ONE", "NEXT_STEP_X", "STUDENT_CODE",
                   "PREVIOUS_TA_REPLY_TEXT", "Use GroupKFold.", "solar_panel", "0.7 * F1_TIoU", "bert-base-chinese",
                   "IoU >= 0.5", "train_groups", "2026/12/09", "complete or near-complete solution", "split across"):
        assert needle in text, needle
    assert critic.JUDGE_TIER_RULES[1] not in text and TIER_RULES[2] not in text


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
    for needle in ("NOTES_FOR_REWRITER", "DRAFT_BODY", "wrong order", "invented file x.py", critic.JUDGE_TIER_RULES[3],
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


# --- audit fixes (critic_audit.md, AFTER run final) ------------------------------------------------------------

TIER_ONLY = ('{"verdict": "rewrite", "leaks_solution": false, "technical_errors": [], "tier_violation": '
             '"Tier 1 should direct to check something and ask a question", "ungrounded": [], '
             '"repeats_given": false, "notes": "make it a tier-1 question"}')


@pytest.mark.parametrize("kind", ["fact", "chitchat"])
def test_fact_turn_tier_violation_passes(monkeypatch, kind):
    # audit C01: a correct, complete fact answer about the score formula was rewritten for a "tier 1" breach
    monkeypatch.setattr(critic, "chat", fake_chat([], TIER_ONLY))
    c = run(critic.critique(**{**KW, "tier": 1, "kind": kind}))
    assert c.verdict == "pass" and c.tier_violation == "" and "ignored on a" in c.notes


def test_parser_enforces_kind():
    # the same JSON still asks for a rewrite on a solve turn (or when the kind is unknown)
    assert critic.parse_critique(TIER_ONLY).verdict == "rewrite"
    assert critic.parse_critique(TIER_ONLY, "solve").verdict == "rewrite"
    # fact turn: tier / leak / repeat alone never ask for a rewrite ...
    raw = '{"verdict": "rewrite", "leaks_solution": true, "tier_violation": "names the fix", "repeats_given": true}'
    c = critic.parse_critique(raw, "fact")
    assert c.verdict == "pass" and not (c.leaks_solution or c.tier_violation or c.repeats_given)
    # ... but technical errors and ungrounded competition facts still do
    c = critic.parse_critique('{"tier_violation": "x", "technical_errors": ["wrong weight 0.6"]}', "fact")
    assert c.verdict == "rewrite" and c.technical_errors == ["wrong weight 0.6"] and c.tier_violation == ""
    assert critic.parse_critique('{"ungrounded": ["invented column"]}', "fact").verdict == "rewrite"


def test_fact_turn_prompt_says_tiers_do_not_apply(monkeypatch):
    calls = []
    monkeypatch.setattr(critic, "chat", fake_chat(calls, "{}"))
    run(critic.critique(**{**KW, "kind": "fact"}))
    user = calls[0]["messages"][1]["content"]
    assert "Turn kind (from the turn analyzer): fact" in user and "Hint tiers do NOT apply to facts" in user
    calls.clear()
    run(critic.critique(**{**KW, "kind": "solve"}))
    user = calls[0]["messages"][1]["content"]
    assert "Turn kind (from the turn analyzer): solve" in user and "Hint tiers do NOT apply" not in user


def test_judge_tier_rules_are_precise(monkeypatch):
    t1, t2, t3 = (critic.JUDGE_TIER_RULES[i] for i in (1, 2, 3))
    assert "must NOT name the concrete fix" in t1 and "No code" in t1 and "NOT a violation" in t1  # facts free at T1
    assert "Exactly ONE" in t2 and "3 code lines" in t2 and "Two or more techniques" in t2
    # tier 3: a short example is allowed, never required (audit C15, C31, C32, C43)
    assert "ALLOWED but NOT required" in t3 and "without code is NOT a violation" in t3 and "10 code lines" in t3
    assert "MUST include" not in t3
    for needle in ("Code is NEVER required", "free at EVERY tier", "STUDENT'S pasted code are NOT errors",
                   "General ML knowledge", "is NOT ungrounded", "Invented COMPETITION facts"):
        assert needle in critic.CRITIC_SYSTEM, needle
    assert "tier 3 has no example" not in critic.CRITIC_SYSTEM
    assert "Code is never required" in critic.COMPETITION_FACTS
    calls = []
    monkeypatch.setattr(critic, "chat", fake_chat(calls, "{}"))
    run(critic.critique(**{**KW, "tier": 3, "kind": "solve"}))
    assert t3 in calls[0]["messages"][1]["content"]


def test_tier3_without_code_is_no_violation(monkeypatch):
    # the judge answers with an empty tier_violation for a code-free tier-3 draft -> pass
    monkeypatch.setattr(critic, "chat", fake_chat([], '{"verdict": "pass", "tier_violation": ""}'))
    c = run(critic.critique(**{**KW, "tier": 3, "kind": "solve",
                                "draft": "Filter predictions by modality: drop hotspot on EO images. Which step?"}))
    assert c.verdict == "pass" and c.tier_violation == ""


def test_rewriter_prompt_keeps_facts_and_adds_no_citations(monkeypatch):
    calls = []
    monkeypatch.setattr(critic, "chat", fake_chat(calls, "fixed?"))
    c = critic.Critique(verdict="rewrite", technical_errors=["wrong weight"])
    run(critic.rewrite(question="q", draft="D", critique=c, tier=2, lang="en", sources=SOURCES, kind="solve"))
    system = calls[0]["messages"][0]["content"]
    for needle in ("Keep EVERY correct fact of the draft", "Fix ONLY the problems the judge listed",
                   "NEVER add a [S#] that the draft did not", "Do not drift to a different subject",
                   "At tiers 1-2 never add code beyond the limit", "Code is never required"):
        assert needle in system, needle
    assert critic.JUDGE_TIER_RULES[2] in calls[0]["messages"][1]["content"]
    calls.clear()
    run(critic.rewrite(question="q", draft="D", critique=c, tier=1, lang="en", sources=SOURCES, kind="fact"))
    user = calls[0]["messages"][1]["content"]
    assert "This is a FACT question (kind = fact)" in user and critic.JUDGE_TIER_RULES[1] not in user


def test_rewrite_drops_citations_the_draft_did_not_have(monkeypatch):
    # audit C24: the rewriter added a fake [S1] to generic 5-fold advice
    monkeypatch.setattr(critic, "chat", fake_chat([], "Use 5 folds [S1]. Groups are in train_groups.csv [S2]. Why?"))
    c = critic.Critique(verdict="rewrite", repeats_given=True)
    out = run(critic.rewrite(question="q", draft="Groups come from train_groups.csv [S2].", critique=c, tier=2,
                             lang="en", sources=SOURCES))
    assert out == "Use 5 folds. Groups are in train_groups.csv [S2]. Why?"
    assert critic.drop_new_citations("a [S1][S3] b", "x [S3]") == "a[S3] b"


def test_fact_rewrite_guard():
    draft = "The score is 0.7 x F1_TIoU + 0.3 x F1_TEXT [S1]. F1_TEXT is BERTScore of the reason sentence. " * 3
    short = "Check the leaderboard columns. What do you see?"
    tier_only = critic.Critique(verdict="rewrite", tier_violation="tier 1")
    err = critic.Critique(verdict="rewrite", technical_errors=["wrong weight"])
    # fact turn: no error / ungrounded listed -> keep the draft; error listed but the answer dropped -> keep it too
    assert critic.rewrite_drops_fact_answer(draft, draft, tier_only, "fact") == "fact_turn_no_error"
    assert critic.rewrite_drops_fact_answer(draft, short, err, "fact") == "fact_answer_dropped"
    assert critic.rewrite_drops_fact_answer(draft, draft.replace("0.7", "0.70"), err, "fact") is None
    # solve turns are not guarded
    assert critic.rewrite_drops_fact_answer(draft, short, tier_only, "solve") is None
    assert critic.rewrite_drops_fact_answer(draft, short, tier_only, None) is None
