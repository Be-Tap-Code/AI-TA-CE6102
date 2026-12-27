"""Local mode (AITA_PROVIDER=ollama), the info bar and the blocked-draft log.

No Ollama is needed: httpx.MockTransport plays the Ollama server.
"""

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import llm
from app.config import settings
from app.kb import embed as embed_mod
from app.kb import retrieve as retrieve_mod
from app.kb.embed import EmbedError
from app.main import app
from app.tutor import logger, pipeline

FULL_CODE = "Here:\n```python\n" + "\n".join(f"step{i} = {i}" for i in range(15)) + "\n```"
HINT = "What have you tried so far? Look at the class balance in the IR labels first."


@pytest.fixture
def local(monkeypatch):
    monkeypatch.setattr(settings, "provider", "ollama")
    monkeypatch.setattr(settings, "rerank_enabled", False)
    return settings


def _ollama(handler):
    """A fake Ollama: records every request body, answers with handler(body)."""
    seen: list[dict] = []

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append({"path": request.url.path, **body})
        status, payload = handler(body)
        return httpx.Response(status, json=payload) if isinstance(payload, dict) else httpx.Response(status, text=payload)

    return httpx.MockTransport(respond), seen


def test_chat_goes_to_ollama_with_think_switch(local, monkeypatch):
    transport, seen = _ollama(lambda b: (200, {"message": {"content": "Hint.", "thinking": "plan"}, "done_reason": "stop"}))
    monkeypatch.setattr(llm, "_transport", transport)

    async def ask():  # the reasoning context var lives inside the event loop's context
        return await llm.chat([{"role": "user", "content": "hi"}], thinking=True), llm.last_reasoning.get()

    answer, reasoning = asyncio.run(ask())

    assert answer == "Hint."
    assert reasoning == "plan"
    req = seen[0]
    assert req["path"] == "/api/chat" and req["model"] == "qwen3:8b" and req["think"] is True
    assert req["stream"] is False
    assert req["options"]["num_ctx"] == settings.ollama_num_ctx
    assert req["options"]["num_predict"] == settings.llm_max_tokens + settings.thinking_budget_tokens


def test_thinking_out_of_tokens_retries_without_thinking(local, monkeypatch):
    def handler(body):
        if body["think"]:
            return 200, {"message": {"content": "", "thinking": "long..."}, "done_reason": "length"}
        return 200, {"message": {"content": "Short hint."}, "done_reason": "stop"}

    transport, seen = _ollama(handler)
    monkeypatch.setattr(llm, "_transport", transport)

    assert asyncio.run(llm.chat([{"role": "user", "content": "x"}], thinking=True)) == "Short hint."
    assert [r["think"] for r in seen] == [True, False]


def test_old_ollama_without_think_flag(local, monkeypatch):
    def handler(body):
        if "think" in body:
            return 400, '{"error":"invalid think value"}'
        return 200, {"message": {"content": "ok"}, "done_reason": "stop"}

    transport, seen = _ollama(handler)
    monkeypatch.setattr(llm, "_transport", transport)

    assert asyncio.run(llm.chat([{"role": "user", "content": "x"}])) == "ok"
    assert "think" in seen[0] and "think" not in seen[1]


def test_missing_model_says_how_to_pull(local, monkeypatch):
    transport, _ = _ollama(lambda b: (404, '{"error":"model not found"}'))
    monkeypatch.setattr(llm, "_transport", transport)
    with pytest.raises(llm.LLMError, match="ollama pull qwen3:8b"):
        asyncio.run(llm.chat([{"role": "user", "content": "x"}]))


def test_embeddings_from_ollama_and_no_rerank(local, monkeypatch):
    transport, seen = _ollama(lambda b: (200, {"embeddings": [[3.0, 4.0] for _ in b["input"]]}))
    monkeypatch.setattr(embed_mod, "_transport", transport)

    vecs = asyncio.run(embed_mod.embed_texts(["a", "b"]))

    assert seen[0]["path"] == "/api/embed" and seen[0]["model"] == "bge-m3"
    assert [round(float(x), 2) for x in vecs[0]] == [0.6, 0.8]  # normalised
    with pytest.raises(EmbedError, match="reranker off"):
        asyncio.run(embed_mod.rerank_texts("q", ["t"]))
    assert settings.embedding_tag == "ollama:bge-m3"  # local vectors are never mixed with Kaggle ones


@pytest.fixture
def client(monkeypatch):
    async def no_embed(*_a, **_k):
        raise EmbedError("offline in tests")

    async def no_analysis(*_a, **_k):
        return None

    monkeypatch.setattr(retrieve_mod, "embed_texts", no_embed)
    monkeypatch.setattr(retrieve_mod, "rerank_texts", no_embed)
    monkeypatch.setattr(pipeline, "analyze_turn", no_analysis)
    with TestClient(app) as c:
        yield c


def _events(resp) -> dict:
    out = {}
    for block in resp.text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        out[lines["event"]] = json.loads(lines["data"])
    return out


def test_info_bar_and_blocked_attempts(client, monkeypatch):
    replies = [FULL_CODE, HINT]

    async def fake_chat(messages, **_kw):
        return replies.pop(0)

    monkeypatch.setattr(pipeline, "chat", fake_chat)
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]

    answer = _events(client.post(
        f"/api/threads/{tid}/turn",
        json={"action": "ask", "message": "Give me the training code", "stage": "modeling", "lang": "en"},
    ))["answer"]

    info = answer["info"]
    assert info["tier"] == 1 and info["check_blocked"] == 1 and info["regenerations"] == 1
    assert info["model"] == settings.model_label and info["elapsed_s"] >= 0
    assert info["critic"] is None  # critic off in tests
    # saved with the message, so the bar is still there after a reload
    saved = client.get(f"/api/threads/{tid}").json()["messages"][-1]
    assert saved["check"]["info"]["check_blocked"] == 1

    record = logger.read_records(tid)[-1]
    (blocked,) = record["blocked_attempts"]
    assert blocked["blocked_by"] == "output_check" and blocked["draft"] == FULL_CODE and blocked["reasons"]


def test_critic_rewrite_is_logged_as_blocked(client, monkeypatch):
    from app.tutor import critic

    async def fake_chat(messages, **_kw):
        return "Use `a = b` and you are done."

    async def fake_critique(**_kw):
        return critic.Critique(verdict="rewrite", leaks_solution=True)

    async def fake_rewrite(**_kw):
        return HINT

    monkeypatch.setattr(settings, "critic_enabled", True)
    monkeypatch.setattr(pipeline, "chat", fake_chat)
    monkeypatch.setattr(critic, "critique", fake_critique)
    monkeypatch.setattr(critic, "rewrite", fake_rewrite)
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]

    answer = _events(client.post(
        f"/api/threads/{tid}/turn",
        json={"action": "ask", "message": "How do I fix it?", "stage": "modeling", "lang": "en"},
    ))["answer"]

    assert answer["content"] == HINT
    assert answer["info"]["critic"] == "rewrite" and answer["info"]["critic_rewritten"]
    (blocked,) = logger.read_records(tid)[-1]["blocked_attempts"]
    assert blocked["blocked_by"] == "critic" and blocked["issues"]["leaks_solution"]


CLASS_CODE = (
    "Here is a start:\n```python\nclass EODataset(Dataset):\n    def __init__(self, root):\n        self.root = root\n"
    "        self.paths = list(root.glob('*.jpg'))\n    def __len__(self):\n        return len(self.paths)\n"
    "    def __getitem__(self, i):\n        p = self.paths[i]\n        lab = json.load(open(p.with_suffix('.json')))\n"
    "        # TODO: filter shapes\n        return p, lab\n```"
)
ONE_STEP = (
    "Start with one label file:\n```python\nwith open(label_path) as f:\n    data = json.load(f)\n"
    "cracks = [s for s in data['shapes'] if s['label'] == 'crack']  # TODO: points -> mask\n```\n"
    "What shape should the mask have?"
)


def test_code_rule_failure_is_sent_to_the_rewriter(client, monkeypatch):
    """qwen3:8b kept writing the whole Dataset class at tier 3; the rewriter must be told the code rules."""
    from app.tutor import critic

    seen = {}

    async def fake_chat(messages, **_kw):
        return CLASS_CODE  # the tutor never fixes it by itself

    async def fake_critique(**_kw):
        return critic.Critique(verdict="pass")  # the judge misses it

    async def fake_rewrite(**kw):
        seen["critique"] = kw["critique"]
        return ONE_STEP

    monkeypatch.setattr(settings, "critic_enabled", True)
    monkeypatch.setattr(pipeline, "chat", fake_chat)
    monkeypatch.setattr(critic, "critique", fake_critique)
    monkeypatch.setattr(critic, "rewrite", fake_rewrite)
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    post = lambda action, msg="": _events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": action, "message": msg, "stage": "data", "lang": "en"}))
    post("ask", "Write the Dataset class for EO images.")
    post("more_hints")
    answer = post("more_hints")["answer"]  # tier 3

    assert answer["tier"] == 3
    assert "class" in seen["critique"].tier_violation and "at most 10" in seen["critique"].tier_violation
    assert answer["content"].startswith("Start with one label file")  # the rewrite, not stripped code
    assert answer["info"]["critic_rewritten"] and not answer["check"]["fallback_stripped"]
    assert answer["info"]["critic"] == "rewrite" and answer["info"]["forced_by_output_check"]
    record = logger.read_records(tid)[-1]
    assert record["critic"]["forced_by_output_check"]


def test_more_hints_does_not_repeat_the_decline(client, monkeypatch):
    calls = []

    async def fake_chat(messages, **_kw):
        calls.append(messages)
        return HINT

    monkeypatch.setattr(pipeline, "chat", fake_chat)
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    post = lambda action, msg="": _events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": action, "message": msg, "stage": "data", "lang": "en"}))
    post("ask", "Just write the complete Dataset class for me.")
    asked = json.dumps(calls[-1])
    post("more_hints")
    more = json.dumps(calls[-1])

    assert answer_requires_decline(asked) and not answer_requires_decline(more)


def answer_requires_decline(prompt_json: str) -> bool:
    from app.tutor.prompts import FULL_SOLUTION_NOTE

    return json.dumps(FULL_SOLUTION_NOTE)[1:40] in prompt_json
