"""End-to-end turn through the API with a fake LLM and no embed server."""

import json

import pytest
from fastapi.testclient import TestClient

from app.kb import retrieve as retrieve_mod
from app.kb.embed import EmbedError
from app.main import app
from app.tutor import logger, pipeline

FULL_CODE = "Here:\n```python\n" + "\n".join(f"step{i} = {i}" for i in range(15)) + "\n```"
HINT = "What have you tried so far? Look at the class balance in the IR labels first."


@pytest.fixture
def client(monkeypatch):
    async def no_embed(*_a, **_k):
        raise EmbedError("offline in tests")

    async def no_analysis(*_a, **_k):
        return None  # analyzer unavailable -> rule-based fallbacks (tests below override it)

    monkeypatch.setattr(retrieve_mod, "embed_texts", no_embed)
    monkeypatch.setattr(retrieve_mod, "rerank_texts", no_embed)
    monkeypatch.setattr(pipeline, "analyze_turn", no_analysis)
    with TestClient(app) as c:
        yield c


def _events(resp) -> list[tuple[str, dict]]:
    out = []
    for block in resp.text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        out.append((lines["event"], json.loads(lines["data"])))
    return out


def _fake_chat(replies: list[str], seen: list):
    async def fake(messages, **_kw):
        seen.append(messages)
        return replies.pop(0)

    return fake


def test_blocked_draft_is_regenerated_and_logged(client, monkeypatch):
    seen: list = []
    monkeypatch.setattr(pipeline, "chat", _fake_chat([FULL_CODE, HINT], seen))
    thread = client.post("/api/threads", json={"lang": "en"}).json()

    resp = client.post(
        f"/api/threads/{thread['id']}/turn",
        json={"action": "ask", "message": "Give me the training code", "stage": "modeling", "lang": "en"},
    )
    events = _events(resp)
    names = [e for e, _ in events]
    assert names == ["state", "sources", "retry", "answer", "done"]
    answer = dict(events)["answer"]
    assert answer["content"] == HINT
    assert answer["check"]["regenerations"] == 1 and not answer["check"]["passed_first_try"]
    # the redo call sees the blocked draft and the rewrite instruction
    assert seen[1][-2] == {"role": "assistant", "content": FULL_CODE}
    assert "blocked by the output check" in seen[1][-1]["content"]

    records = logger.read_records(thread["id"])
    assert [r["role"] for r in records] == ["user", "assistant"]
    assert records[1]["stage"] == "modeling" and records[1]["tier"] == 1
    assert records[1]["blocked_drafts"] == [FULL_CODE]
    assert client.get("/api/logs/verify").json()["ok"]


TIER2 = "Try one concrete technique: class-balanced sampling of images that contain hotspot. Why could it help?"
TIER3 = "One step:\n```python\nweights = 1.0 / counts[labels]  # TODO: counts per class\nsampler = WeightedRandomSampler(weights, len(weights))\n```\nWhat do you set as num_samples?"


def test_more_hints_and_new_question_drive_tiers(client, monkeypatch):
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, TIER2, TIER3, HINT], []))
    tid = client.post("/api/threads", json={"lang": "vi"}).json()["id"]
    turn = lambda action, msg="": dict(_events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": action, "message": msg, "stage": "data", "lang": "vi"}
    )))["state"]

    # the UI sends the first message of a thread as "new_question": it is still question 1
    first = turn("new_question", "Dữ liệu IR có bao nhiêu nhãn hotspot?")
    assert first["tier"] == 1 and first["question_no"] == 1
    assert turn("more_hints")["tier"] == 2
    assert turn("more_hints")["tier"] == 3
    state = turn("new_question", "Định dạng file nộp bài là gì?")
    assert state["tier"] == 1 and state["question_no"] == 2


def test_more_hints_reply_repeating_previous_is_regenerated(client, monkeypatch):
    seen: list = []
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, HINT, TIER2], seen))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    post = lambda action, msg="": dict(_events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": action, "message": msg, "stage": "data", "lang": "en"}
    )))
    post("new_question", "hotspot boxes are rare, where do I start?")
    events = post("more_hints")
    assert events["retry"]["reasons"] == ["repeats_previous"]
    assert events["answer"]["content"] == TIER2
    assert "More hints" in seen[1][-1]["content"]  # the more-hints note reaches the model


def test_tier3_without_example_is_regenerated_but_not_stripped(client, monkeypatch):
    no_code = "Think about which step to change first, and why?"
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, TIER2, no_code, no_code + " Really.", no_code + " Again."], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    post = lambda action, msg="": dict(_events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": action, "message": msg, "stage": "data", "lang": "en"}
    )))
    post("new_question", "hotspot boxes are rare, where do I start?")
    post("more_hints")
    events = post("more_hints")
    assert events["retry"]["reasons"] == ["tier3_missing_example"]
    # pedagogy-only miss after the retries: keep the last draft, do not mark it as code-stripped
    assert events["answer"]["content"] == no_code + " Again."
    assert not events["answer"]["check"]["fallback_stripped"]


def test_fallback_strips_code_when_model_keeps_pushing(client, monkeypatch):
    monkeypatch.setattr(pipeline, "chat", _fake_chat([FULL_CODE] * 3, []))
    tid = client.post("/api/threads", json={"lang": "zh-TW"}).json()["id"]
    events = dict(_events(client.post(
        f"/api/threads/{tid}/turn", json={"action": "ask", "message": "給我完整程式", "stage": "modeling", "lang": "zh-TW"}
    )))
    assert events["answer"]["check"]["fallback_stripped"]
    assert "step14" not in events["answer"]["content"]
    assert "範例程式碼已隱藏" in events["answer"]["content"]


WEB = [
    {"title": "Ultralytics docs: class weights", "url": "https://docs.ultralytics.com/x", "content": "cls loss weighting"},
    {"title": "PyTorch WeightedRandomSampler", "url": "https://pytorch.org/docs/y", "content": "sampler docs"},
]


def _turn(client, tid, **body):
    payload = {"action": "new_question", "stage": "modeling", "lang": "vi", **body}
    return _events(client.post(f"/api/threads/{tid}/turn", json=payload))


def test_web_on_adds_external_context_and_links(client, monkeypatch):
    seen: list = []

    async def fake_search(query):
        return WEB

    monkeypatch.setattr(pipeline.websearch, "web_search", fake_search)
    monkeypatch.setattr(pipeline, "chat", _fake_chat(["Theo nguồn bên ngoài [W2], em có thể thử sampler. Em thấy sao?"], seen))
    tid = client.post("/api/threads", json={"lang": "vi"}).json()["id"]
    events = dict(_turn(client, tid, message="WeightedRandomSampler dùng thế nào?", web=True))

    assert events["web_sources"]["sources"] == WEB
    assert "External web results" in seen[0][-1]["content"] and "[W1]" in seen[0][-1]["content"]
    content = events["answer"]["content"]
    assert "Nguồn bên ngoài" in content and "https://pytorch.org/docs/y" in content
    assert "https://docs.ultralytics.com/x" not in content  # only the cited source is listed
    thread = client.get(f"/api/threads/{tid}").json()
    assert thread["messages"][-1]["web_sources"] == WEB
    rec = logger.read_records(tid)[-1]
    assert rec["web"] and rec["web_urls"] == [w["url"] for w in WEB]


def test_suggests_web_when_kb_has_nothing_relevant(client, monkeypatch):
    async def weak_retrieve(db, query):
        return {"sources": [], "degraded": None, "best_score": 0.03}

    monkeypatch.setattr(pipeline, "retrieve", weak_retrieve)
    monkeypatch.setattr(pipeline.websearch, "available", lambda: True)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT], []))
    tid = client.post("/api/threads", json={"lang": "vi"}).json()["id"]
    events = dict(_turn(client, tid, message="YOLOv8 dùng loss gì cho box?"))
    assert events["answer"]["suggest_web"] is True
    assert "web_sources" not in events  # nothing searched until the student agrees


def test_web_error_still_answers_from_kb(client, monkeypatch):
    async def broken(query):
        raise pipeline.websearch.WebSearchError("web search quota or rate limit reached")

    monkeypatch.setattr(pipeline.websearch, "web_search", broken)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT], []))
    tid = client.post("/api/threads", json={"lang": "vi"}).json()["id"]
    events = dict(_turn(client, tid, message="Câu hỏi bất kỳ", web=True))
    assert "quota" in events["web_error"]["message"]
    assert events["answer"]["content"] == HINT


@pytest.mark.parametrize(
    "reply,expected",
    [
        ("Chào em! Mình sẽ hướng dẫn em.", "Mình sẽ hướng dẫn em."),
        ("Xin chào em, em đã thử gì rồi?", "Em đã thử gì rồi?"),
        ("Hi there! What did you try?", "What did you try?"),
        ("你好！你試過什麼？", "你試過什麼？"),
        ("Chào mừng em đến với cuộc thi.", "Chào mừng em đến với cuộc thi."),  # not a bare greeting
    ],
)
def test_greeting_stripped_after_first_reply(reply, expected):
    assert pipeline._clean(reply, strip_greeting=True) == expected
    assert pipeline._clean(reply, strip_greeting=False) == reply


@pytest.mark.parametrize(
    "msg,expected",
    [
        ("Hiện tại ban tổ chức có update gì mới chưa? TA có thể lên mạng tìm giúp em không?", True),
        ("Can you search the web for the latest YOLO release?", True),
        ("可以幫我上網查最新消息嗎？", True),
        ("Ban tổ chức có thông báo gì mới không?", True),
        ("Are there any announcements from the organizer?", True),
        ("主辦單位有什麼公告嗎？", True),
        ("Any news about the deadline?", True),
        ("F1_TIoU được tính như thế nào?", False),
        ("Làm sao chia validation set cho hợp lý?", False),
    ],
)
def test_web_intent(msg, expected):
    assert pipeline.wants_web(msg) is expected


def test_suggests_web_when_student_asks_to_look_online(client, monkeypatch):
    monkeypatch.setattr(pipeline.websearch, "available", lambda: True)
    monkeypatch.setattr(pipeline, "chat", _fake_chat(["Chào em! Bật công tắc Web nhé.", "Chào em! Hỏi tiếp."], []))
    tid = client.post("/api/threads", json={"lang": "vi"}).json()["id"]
    first = dict(_turn(client, tid, message="Xin chào, cuộc thi này nói về gì?"))
    assert first["answer"]["content"].startswith("Chào em!")  # first reply may greet
    second = dict(_turn(client, tid, action="ask", message="Ban tổ chức có update gì mới không? Lên mạng tìm giúp em."))
    assert second["answer"]["suggest_web"] is True
    assert second["answer"]["content"] == "Hỏi tiếp."  # later replies do not greet


def _analysis(**kw):
    from app.tutor.analyzer import TurnAnalysis

    base = dict(kind="solve", needs_web=False, web_query="", same_problem=False, tried="")
    return TurnAnalysis(**(base | kw))


def test_solve_turn_uses_thinking_fact_turn_does_not(client, monkeypatch):
    calls: list = []

    async def fake_chat(messages, **kw):
        calls.append(kw.get("thinking", False))
        return HINT

    kinds = iter(["solve", "fact"])

    async def fake_analyze(*_a, **_k):
        return _analysis(kind=next(kinds))

    monkeypatch.setattr(pipeline, "chat", fake_chat)
    monkeypatch.setattr(pipeline, "analyze_turn", fake_analyze)
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    solve = dict(_turn(client, tid, message="My loss does not go down, what should I check?"))
    fact = dict(_turn(client, tid, message="When is the report deadline?"))
    assert "thinking" in solve and "thinking" not in fact
    assert calls == [True, False]
    assert logger.read_records(tid)[1]["analysis"]["kind"] == "solve"


def test_analyzer_needs_web_drives_suggestion_and_query(client, monkeypatch):
    queries: list = []

    async def fake_analyze(*_a, **_k):
        return _analysis(kind="fact", needs_web=True, web_query="YOLOv8 box loss CIoU DFL")

    async def fake_search(q):
        queries.append(q)
        return WEB

    monkeypatch.setattr(pipeline, "analyze_turn", fake_analyze)
    monkeypatch.setattr(pipeline.websearch, "available", lambda: True)
    monkeypatch.setattr(pipeline.websearch, "web_search", fake_search)
    monkeypatch.setattr(pipeline, "chat", _fake_chat(["A fact. Any question?", "Per [W1] it is CIoU. Verify it!"], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    first = dict(_turn(client, tid, message="Which loss does YOLOv8 use for boxes?"))
    assert first["answer"]["suggest_web"] is True and queries == []
    dict(_turn(client, tid, action="ask", message="Which loss does YOLOv8 use for boxes?", web=True))
    assert queries == ["YOLOv8 box loss CIoU DFL"]  # the analyzer's English query, not the raw message


def test_analyzer_parses_and_sanitizes(monkeypatch):
    import asyncio

    from app.tutor import analyzer

    async def fake_chat(messages, **kw):
        assert kw["temperature"] == 0.0 and not kw.get("thinking")
        return 'Sure: {"kind": "integrity", "needs_web": true, "web_query": "x", "same_problem": false, "tried": ""}'

    monkeypatch.setattr(analyzer, "chat", fake_chat)
    result = asyncio.run(analyzer.analyze_turn("Can I fix test polygons by hand?", None, []))
    assert result.kind == "integrity" and result.needs_web is False and result.web_query == ""

    async def broken(messages, **kw):
        return "not json"

    monkeypatch.setattr(analyzer, "chat", broken)
    assert asyncio.run(analyzer.analyze_turn("hi", None, [])) is None


def test_split_reasoning():
    from app.llm import _split_reasoning

    answer, reasoning, truncated = _split_reasoning({"content": "<think>plan the hint</think>\n\nTry X?"})
    assert (answer, reasoning, truncated) == ("Try X?", "plan the hint", False)
    assert _split_reasoning({"content": "<think>still thinking..."})[2] is True
    assert _split_reasoning({"content": "Hi", "reasoning_content": "r"}) == ("Hi", "r", False)


@pytest.mark.parametrize(
    "reply,ns,nw,out,removed",
    [
        ("Theo [W1] và [S1].", 1, 0, "Theo và [S1].", ["[W1]"]),
        ("Xem [S3], [S1] và [W2].", 2, 2, "Xem, [S1] và [W2].", ["[S3]"]),
        ("Không có nguồn nào.", 0, 0, "Không có nguồn nào.", []),
        ("Bad [S0] [W0].", 3, 3, "Bad.", ["[S0]", "[W0]"]),
    ],
)
def test_sanitize_citations(reply, ns, nw, out, removed):
    assert pipeline._sanitize_citations(reply, ns, nw) == (out, removed)


@pytest.mark.parametrize(
    "msg,expected",
    [("Em có", True), ("vâng", True), ("好", True), ("是的", True), ("sure", True), ("OK!", True),
     ("yes please do", True), ("YOLOv8 dùng hàm loss gì cho bounding box?", False)],
)
def test_is_short_reply(msg, expected):
    assert pipeline.is_short_reply(msg) is expected


def test_web_query_fallback_keeps_competition_context():
    assert pipeline._web_query("", "Ban tổ chức có thông báo gì mới không?").startswith("AI CUP 2026")
    assert pipeline._web_query(None, "x").startswith("AI CUP 2026")
    assert pipeline._web_query("YOLOv8 box loss", "x") == "YOLOv8 box loss"


def test_web_search_without_analysis_query_is_contextualized(client, monkeypatch):
    queries: list = []

    async def fake_search(q):
        queries.append(q)
        return WEB

    monkeypatch.setattr(pipeline.websearch, "web_search", fake_search)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT], []))
    tid = client.post("/api/threads", json={"lang": "vi"}).json()["id"]
    _turn(client, tid, message="Ban tổ chức có thông báo gì mới không?", web=True)
    assert queries and queries[0].startswith("AI CUP 2026") and "Ban tổ chức" in queries[0]


def test_hallucinated_citations_removed_and_logged(client, monkeypatch):
    monkeypatch.setattr(pipeline, "chat", _fake_chat(["Theo [W1] và [S7] thì cứ thử. Em thấy sao?"], []))
    tid = client.post("/api/threads", json={"lang": "vi"}).json()["id"]
    events = dict(_turn(client, tid, message="Câu hỏi bất kỳ"))
    assert "[W1]" not in events["answer"]["content"] and "[S7]" not in events["answer"]["content"]
    assert logger.read_records(tid)[-1]["removed_citations"] == ["[S7]", "[W1]"]


def test_short_reply_continues_previous_question(client, monkeypatch):
    seen_args: list = []

    async def fake_analyze(*a, **k):
        seen_args.append((a, k))
        return _analysis(kind="fact")

    queried: list = []

    async def fake_retrieve(db, query):
        queried.append(query)
        return {"sources": [], "degraded": None, "best_score": 0.9}

    async def fake_search(q):
        return WEB

    monkeypatch.setattr(pipeline.websearch, "web_search", fake_search)
    monkeypatch.setattr(pipeline, "analyze_turn", fake_analyze)
    monkeypatch.setattr(pipeline, "retrieve", fake_retrieve)
    monkeypatch.setattr(pipeline, "chat", _fake_chat(["Papers [W1]? Muốn biết thêm về model không?", HINT], []))
    tid = client.post("/api/threads", json={"lang": "vi"}).json()["id"]
    _turn(client, tid, message="Các paper về solar panel dùng gì?", web=True)
    _turn(client, tid, action="ask", message="Em có")
    assert queried[1] == "Các paper về solar panel dùng gì? Em có"
    (a, k) = seen_args[1]
    assert a[0] == queried[1] and k["web_requested"] is False
    assert k["previous_reply"].startswith("Papers [W1]?")
    assert seen_args[0][1]["web_requested"] is True and seen_args[0][1]["previous_reply"] is None
    assert logger.read_records(tid)[2]["content"] == "Em có"  # stored message unchanged


def test_analyzer_web_requested_forces_query_and_gets_previous_reply(monkeypatch):
    import asyncio

    from app.tutor import analyzer

    prompts: list = []

    async def fake_chat(messages, **kw):
        prompts.append(messages[0]["content"])
        return '{"kind": "fact", "needs_web": false, "web_query": "AI CUP 2026 solar panel defect detection announcements", "same_problem": true, "tried": ""}'

    monkeypatch.setattr(analyzer, "chat", fake_chat)
    r = asyncio.run(analyzer.analyze_turn("tin moi?", "prev q", [], web_requested=True, previous_reply="TA said BERTScore stuff"))
    assert r.needs_web is False and r.web_query.startswith("AI CUP 2026")
    assert "MUST be a non-empty" in prompts[0] and "TA said BERTScore stuff" in prompts[0]
    r = asyncio.run(analyzer.analyze_turn("tin moi?", None, [], web_requested=False))
    assert r.web_query == "" and "MUST be a non-empty" not in prompts[1]


BUGGY = (
    "Why does my loss not drop?\n```python\nfor x, y in dl:\n    loss = crit(model(x), y)\n"
    "    loss.backward()\n    opt.step()\n```"
)
BAD_ORDER = "One step:\n```python\nloss.backward()\nopt.zero_grad()\nopt.step()  # TODO\n```\nWhy?"
GOOD_ORDER = "One step:\n```python\nopt.zero_grad()  # TODO: where?\nloss.backward()\nopt.step()\n```\nWhy?"


def test_pasted_code_turns_debug_code_on_for_the_whole_question(client, monkeypatch):
    kws: list[dict] = []
    real = pipeline.build_messages

    def spy(*a, **kw):
        kws.append(kw)
        return real(*a, **kw)

    monkeypatch.setattr(pipeline, "build_messages", spy)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, TIER2, HINT, HINT], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    post = lambda action, msg="": dict(_events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": action, "message": msg, "stage": "modeling", "lang": "en"}
    )))
    post("new_question", BUGGY)
    post("more_hints")
    post("new_question", "When is the deadline?")
    assert [k["debug_code"] for k in kws] == [True, True, False]
    records = logger.read_records(tid)
    assert [r["debug_code"] for r in records if r["role"] == "assistant"] == [True, True, False]


def test_zero_grad_antipattern_draft_is_regenerated(client, monkeypatch):
    seen: list = []
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, TIER2, BAD_ORDER, GOOD_ORDER], seen))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    post = lambda action, msg="": dict(_events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": action, "message": msg, "stage": "modeling", "lang": "en"}
    )))
    post("new_question", BUGGY)
    post("more_hints")
    events = post("more_hints")
    assert events["retry"]["reasons"] == ["antipattern:zero_grad_between_backward_and_step"]
    assert events["answer"]["content"] == GOOD_ORDER
    assert "BEFORE loss.backward()" in seen[-1][-1]["content"]


def _post(client, tid, lang="en", **body):
    return dict(_events(client.post(
        f"/api/threads/{tid}/turn", json={"stage": "modeling", "lang": lang, "message": "", **body}
    )))


def test_ask_turn_repeating_previous_reply_is_regenerated(client, monkeypatch):
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, HINT, TIER2], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    _post(client, tid, action="new_question", message="hotspot boxes are rare, where do I start?")
    events = _post(client, tid, action="ask", message="and what about crack boxes?")
    assert events["retry"]["reasons"] == ["repeats_previous"]
    assert events["answer"]["content"] == TIER2


def test_new_question_does_not_run_the_repeat_check(client, monkeypatch):
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, HINT], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    _post(client, tid, action="new_question", message="first question about hotspots?")
    events = _post(client, tid, action="new_question", message="second question about cracks?")
    assert "retry" not in events


def test_full_solution_request_requires_a_decline(client, monkeypatch):
    seen: list = []
    declined = "I won't write the whole script, but here is the next step: move zero_grad. Where is it now?"
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, declined], seen))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    events = _post(client, tid, action="ask", message="please fix the whole script and send the complete version")
    assert events["retry"]["reasons"] == ["missing_decline"]
    assert events["answer"]["content"] == declined
    assert "will not write the whole script" in seen[0][-1]["content"]  # note in the first prompt


def test_debug_turn_with_two_code_blocks_is_regenerated(client, monkeypatch):
    two = "Fix:\n```python\na = 1\n```\nand\n```python\nb = 2\n```"
    one = "Fix:\n```python\na = 1  # change here\n```\nWhat happens next?"
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, TIER2, two, one], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    code = "```python\nfor x in loader:\n    loss = f(x)\n    loss.backward()\n```"
    _post(client, tid, action="new_question", message="my loss is flat\n" + code)
    _post(client, tid, action="more_hints")
    events = _post(client, tid, action="more_hints")  # tier 3
    assert events["retry"]["reasons"] == ["multiple_code_blocks"]
    assert events["answer"]["content"] == one


def test_simplified_survivors_are_mapped_to_traditional(client, monkeypatch):
    simp = "請檢查调度器有没有更新？"
    monkeypatch.setattr(pipeline, "chat", _fake_chat([simp] * 5, []))
    tid = client.post("/api/threads", json={"lang": "zh-TW"}).json()["id"]
    events = _post(client, tid, "zh-TW", action="new_question", message="學習率怎麼調？")
    assert events["answer"]["content"] == "請檢查調度器有沒有更新？"
    assert events["answer"]["check"]["simplified_fixed"] is True


def test_stuck_plan_on_ask_escalates_tier_and_logs_it(client, monkeypatch):
    plans = iter([_analysis(), _analysis(same_problem=True, stuck=True, student_idea="split is wrong", next_step="count groups")])
    seen: list = []

    async def fake_analyze(*_a, **k):
        seen.append(k)
        return next(plans)

    monkeypatch.setattr(pipeline, "analyze_turn", fake_analyze)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, TIER2], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    first = _turn(client, tid, message="My val score is bad, where do I start?", lang="en")
    assert dict(first)["state"]["tier"] == 1
    second = _turn(client, tid, action="ask", message="still not working", lang="en")
    states = [d for e, d in second if e == "state"]
    assert [s["tier"] for s in states] == [1, 2] and states[1]["auto"] is True
    answer = dict(second)["answer"]
    assert answer["tier"] == 2 and answer["check"]["auto_escalated"] is True
    assert [m["role"] for m in seen[1]["recent"]] == ["user", "assistant"]  # planner sees the turns of this question
    rec = logger.read_records(tid)[-1]
    assert rec["tier"] == 2 and rec["tier_policy"]["auto_escalated"] is True
    assert rec["tier_policy"]["reason"] == "stuck_no_progress"
    assert rec["analysis"]["stuck"] is True and rec["analysis"]["student_idea"] == "split is wrong"
    thread = client.get(f"/api/threads/{tid}").json()
    assert thread["tier"] == 2 and thread["messages"][2]["tier"] == 2


def test_different_problem_plan_starts_new_question(client, monkeypatch):
    plans = iter([_analysis(), _analysis(same_problem=False, kind="fact")])

    async def fake_analyze(*_a, **_k):
        return next(plans)

    monkeypatch.setattr(pipeline, "analyze_turn", fake_analyze)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT, TIER2], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    _turn(client, tid, message="My val score is bad, where do I start?", lang="en")
    ev = _turn(client, tid, action="ask", message="When is the deadline?", lang="en")
    state = [d for e, d in ev if e == "state"][-1]
    assert state["tier"] == 1 and state["question_no"] == 2 and state["auto"] is True
    assert logger.read_records(tid)[-1]["tier_policy"]["reason"] == "new_problem"


def test_critic_rewrites_a_leaking_draft(client, monkeypatch):
    from app.config import settings
    from app.tutor import critic as critic_mod

    monkeypatch.setattr(settings, "critic_enabled", True)
    seen = {}

    async def fake_critique(**kw):
        seen["critique"] = kw
        return critic_mod.Critique(verdict="rewrite", leaks_solution=True, technical_errors=[], tier_violation="",
                                   ungrounded=[], repeats_given=False, notes="gives the whole fix")

    async def fake_rewrite(**kw):
        seen["rewrite"] = kw
        return "I won't write the whole fix. Look at where gradients are reset in your loop — what order do you see?"

    monkeypatch.setattr(pipeline.critic, "critique", fake_critique)
    monkeypatch.setattr(pipeline.critic, "rewrite", fake_rewrite)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    events = _events(client.post(f"/api/threads/{tid}/turn",
                                 json={"action": "new_question", "message": "Why is my loss unstable?", "stage": "modeling", "lang": "en"}))
    names = [e for e, _ in events]
    assert "critic" in names and "rewrite" in names
    answer = dict(events)["answer"]
    assert answer["content"].startswith("I won't write the whole fix")
    assert answer["check"]["critic_rewritten"] is True and answer["check"]["critic_verdict"] == "rewrite"
    assert seen["rewrite"]["critique"].leaks_solution
    rec = logger.read_records(tid)[-1]
    assert rec["critic"]["rewritten"] and rec["critic"]["critique"]["leaks_solution"]


def test_critic_rewrite_that_breaks_code_rules_is_rejected(client, monkeypatch):
    from app.config import settings
    from app.tutor import critic as critic_mod

    monkeypatch.setattr(settings, "critic_enabled", True)

    async def fake_critique(**kw):
        return critic_mod.Critique(verdict="rewrite", leaks_solution=False, technical_errors=["x"], tier_violation="",
                                   ungrounded=[], repeats_given=False, notes="")

    async def fake_rewrite(**kw):
        return FULL_CODE  # 15 code lines at tier 1: must not replace the checked draft

    monkeypatch.setattr(pipeline.critic, "critique", fake_critique)
    monkeypatch.setattr(pipeline.critic, "rewrite", fake_rewrite)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    answer = dict(_events(client.post(f"/api/threads/{tid}/turn",
                                      json={"action": "new_question", "message": "help", "stage": "modeling", "lang": "en"})))["answer"]
    assert answer["content"] == HINT and answer["check"]["critic_rewritten"] is False
    assert logger.read_records(tid)[-1]["critic"]["rewrite_rejected"]


def test_critic_unavailable_keeps_draft(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "critic_enabled", True)

    async def none(**kw):
        return None

    monkeypatch.setattr(pipeline.critic, "critique", none)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    answer = dict(_events(client.post(f"/api/threads/{tid}/turn",
                                      json={"action": "new_question", "message": "help", "stage": "modeling", "lang": "en"})))["answer"]
    assert answer["content"] == HINT and answer["check"]["critic_verdict"] is None


FACT_ANSWER = ("The final score is `0.7 x F1_TIoU + 0.3 x F1_TEXT`. F1_TEXT is the BERTScore (bert-base-chinese) of "
               "the `reason` sentence against Traditional Chinese references, for defects matched at IoU >= 0.5. "
               "Which part would you like to look at first?")


@pytest.mark.parametrize("kind", ["fact", "solve"])
def test_pipeline_passes_turn_kind_to_critic_and_rewriter(client, monkeypatch, kind):
    from app.config import settings
    from app.tutor import critic as critic_mod

    monkeypatch.setattr(settings, "critic_enabled", True)
    seen = {}

    async def fake_analyze(*_a, **_k):
        return _analysis(kind=kind)

    async def fake_critique(**kw):
        seen["critique"] = kw
        return critic_mod.Critique(verdict="rewrite", technical_errors=["wrong claim"], notes="fix it")

    async def fake_rewrite(**kw):
        seen["rewrite"] = kw
        return HINT + " Also check the IR label counts per class."

    monkeypatch.setattr(pipeline, "analyze_turn", fake_analyze)
    monkeypatch.setattr(pipeline.critic, "critique", fake_critique)
    monkeypatch.setattr(pipeline.critic, "rewrite", fake_rewrite)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([HINT], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    _turn(client, tid, message="How is the score computed?", lang="en")
    assert seen["critique"]["kind"] == kind and seen["rewrite"]["kind"] == kind


def test_fact_turn_rewrite_that_drops_the_answer_keeps_the_draft(client, monkeypatch):
    # audit C01: the rewrite replaced a correct score-formula answer by an unrelated leaderboard question
    from app.config import settings
    from app.tutor import critic as critic_mod

    monkeypatch.setattr(settings, "critic_enabled", True)

    async def fake_analyze(*_a, **_k):
        return _analysis(kind="fact")

    async def fake_critique(**kw):
        return critic_mod.Critique(verdict="rewrite", ungrounded=["x"], notes="")

    async def fake_rewrite(**kw):
        return "Check the leaderboard columns. What do you see?"

    monkeypatch.setattr(pipeline, "analyze_turn", fake_analyze)
    monkeypatch.setattr(pipeline.critic, "critique", fake_critique)
    monkeypatch.setattr(pipeline.critic, "rewrite", fake_rewrite)
    monkeypatch.setattr(pipeline, "chat", _fake_chat([FACT_ANSWER], []))
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    answer = dict(_turn(client, tid, message="How is the final score computed?", lang="en"))["answer"]
    assert answer["content"].startswith("The final score is") and answer["check"]["critic_rewritten"] is False
    assert logger.read_records(tid)[-1]["critic"]["rewrite_rejected"] == ["fact_answer_dropped"]
