from app.tutor.prompts import SYSTEM_PROMPT, TIER_RULES, build_messages, format_web_context


def test_citation_rules():
    assert "ONLY for a statement that the cited passage actually contains" in SYSTEM_PROMPT
    assert "WITHOUT any citation" in SYSTEM_PROMPT
    assert "NEVER say it comes from the AI CUP documents" in SYSTEM_PROMPT
    assert "only when web results are actually provided" in SYSTEM_PROMPT


def test_short_reply_and_integrity_rules():
    assert "short reply" in SYSTEM_PROMPT
    assert "Public/Private subset" in SYSTEM_PROMPT
    assert "ONE short sentence" in SYSTEM_PROMPT


def test_tier_rules():
    assert "no `def` or `class`" in TIER_RULES[3] and "TOP-LEVEL" in TIER_RULES[3]
    assert "invent file" in TIER_RULES[1]


def test_web_header_ignores_unrelated():
    h = format_web_context([{"title": "t", "url": "u", "content": "c"}])
    assert "Ignore any result" in h and "unrelated" in h


def test_build_messages_formats():
    for t in (1, 2, 3):
        m = build_messages(question="q", history=[], sources=[], tier=t, stage="data", lang="vi")
        assert m[0]["role"] == "system" and f"TIER {t}" in m[0]["content"]


def _user(tier, **kw):
    return build_messages(question="q", history=[], sources=[], tier=tier, stage="modeling", lang="en", **kw)[-1][
        "content"
    ]


def test_debug_protocol_only_when_requested():
    for t in (1, 2, 3):
        assert "DEBUG PROTOCOL" not in _user(t)
        assert "DEBUG PROTOCOL" in _user(t, debug_code=True)


def test_debug_protocol_differs_per_tier_and_keeps_language_last():
    u1, u2, u3 = (_user(t, debug_code=True) for t in (1, 2, 3))
    assert len({u1, u2, u3}) == 3
    assert "Do not name the bug" in u1 and "ONE question" in u1
    assert "ONE bug" in u2 and "at most 3 lines" in u2
    assert "at most 10 lines" in u3 and "ONE bug" in u3
    for t in (1, 2, 3):
        for kw in ({"debug_code": True}, {"debug_code": True, "more_hints": True}):
            u = _user(t, **kw)
            assert u.endswith("Reply in English.")
            assert u.index("DEBUG PROTOCOL") < u.rindex("Reply in English.")


def test_debug_protocol_checklist_and_single_block():
    u = _user(2, debug_code=True)
    assert "data split / labels" in u and "device of inputs AND targets" in u and "learning rate" in u
    assert "at most ONE code block" in u
    assert "Checklist" not in _user(2)


def test_full_solution_note_only_when_requested():
    assert "will not write the whole script" in _user(1, wants_full_solution=True)
    assert "will not write the whole script" not in _user(1)
