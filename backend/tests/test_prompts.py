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
