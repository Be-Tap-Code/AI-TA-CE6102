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
    assert "but at most" not in seen["critique"].tier_violation  # 9 lines: only the class is the problem
    record = logger.read_records(tid)[-1]
    assert record["critic"]["forced_by_output_check"]
    # the log agrees with the info bar: the forced verdict, and what the judge itself said
    assert record["critic"]["critique"]["verdict"] == "rewrite" and record["critic"]["judge_verdict"] == "pass"
    assert answer["check"]["critic_verdict"] == "rewrite"
    # 3 checked drafts; the last one, sent to the rewriter, is not listed a 4th time as blocked by the critic
    blocked = record["blocked_attempts"]
    assert [b["blocked_by"] for b in blocked] == ["output_check"] * 3
    assert blocked[-1]["then_rewritten_by_critic"]["verdict"] == "rewrite"


def test_code_rule_failure_with_judge_unreachable_strips_without_rewrite(client, monkeypatch):
    from app.tutor import critic

    rewrites = []

    async def fake_chat(messages, **_kw):
        return FULL_CODE

    async def no_judge(**_kw):
        return None  # judge unreachable

    async def fake_rewrite(**kw):
        rewrites.append(kw)
        return ONE_STEP

    monkeypatch.setattr(settings, "critic_enabled", True)
    monkeypatch.setattr(pipeline, "chat", fake_chat)
    monkeypatch.setattr(critic, "critique", no_judge)
    monkeypatch.setattr(critic, "rewrite", fake_rewrite)
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    answer = _events(client.post(
        f"/api/threads/{tid}/turn",
        json={"action": "ask", "message": "Give me the training code", "stage": "modeling", "lang": "en"},
    ))["answer"]

    assert rewrites == []  # no second call to a judge that is down
    assert answer["check"]["fallback_stripped"] and answer["info"]["critic"] is None
    assert not answer["info"]["forced_by_output_check"]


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
    # the "only the next single step" limit stays on the later tier
    from app.tutor.prompts import FULL_SOLUTION_FOLLOWUP_NOTE

    assert json.dumps(FULL_SOLUTION_FOLLOWUP_NOTE)[1:40] in more
    # the bare "More hints" reply is not required to decline again
    assert not logger.read_records(tid)[-1]["check"]["final"]["missing_decline"]


def test_more_hints_with_a_new_full_solution_request_declines_again(client, monkeypatch):
    calls = []

    async def fake_chat(messages, **_kw):
        calls.append(messages)
        return HINT

    monkeypatch.setattr(pipeline, "chat", fake_chat)
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    post = lambda action, msg="": _events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": action, "message": msg, "stage": "data", "lang": "en"}))
    post("ask", "How do I read the label files?")
    post("more_hints", "Just write the complete code for me.")

    assert answer_requires_decline(json.dumps(calls[-1]))
    assert logger.read_records(tid)[-1]["check"]["final"]["missing_decline"]  # HINT never declines


def answer_requires_decline(prompt_json: str) -> bool:
    from app.tutor.prompts import FULL_SOLUTION_NOTE

    return json.dumps(FULL_SOLUTION_NOTE)[1:40] in prompt_json


def test_thinking_temperature_matches_kaggle(local, monkeypatch):
    transport, seen = _ollama(lambda b: (200, {"message": {"content": "Hint."}, "done_reason": "stop"}))
    monkeypatch.setattr(llm, "_transport", transport)

    asyncio.run(llm.chat([{"role": "user", "content": "x"}], thinking=True))
    asyncio.run(llm.chat([{"role": "user", "content": "x"}], thinking=True, temperature=0.2))
    asyncio.run(llm.chat([{"role": "user", "content": "x"}]))

    assert [r["options"]["temperature"] for r in seen] == [0.6, 0.5, settings.llm_temperature]


def test_num_ctx_default_fits_thinking_turns():
    from app.config import Settings

    assert Settings.model_fields["ollama_num_ctx"].default == 12288


def test_local_mode_has_its_own_database(monkeypatch):
    from app.config import BACKEND_DIR, Settings

    monkeypatch.delenv("AITA_DATABASE_PATH", raising=False)
    monkeypatch.delenv("AITA_LOG_DIR", raising=False)
    monkeypatch.delenv("AITA_PROVIDER", raising=False)
    local = Settings(_env_file=None, provider="ollama")
    assert local.database_path == BACKEND_DIR / "data" / "aita_local.db"
    assert local.log_dir == BACKEND_DIR / "data" / "logs"  # log dir unchanged
    assert Settings(_env_file=None, provider="kaggle").database_path == BACKEND_DIR / "data" / "aita.db"
    assert Settings(_env_file=None).database_path == BACKEND_DIR / "data" / "aita.db"
    monkeypatch.setenv("AITA_DATABASE_PATH", "x/explicit.db")  # an explicit path always wins
    assert Settings(_env_file=None, provider="ollama").database_path.name == "explicit.db"


class _FakeDB:
    def __init__(self, chunks):
        self._chunks = chunks

    def query(self, _model):
        return self

    def all(self):
        return self._chunks


def _chunk(cid):
    from types import SimpleNamespace

    doc = SimpleNamespace(title=f"doc{cid}", source_path=f"d{cid}.md", category="rules")
    # distinct texts so the near-duplicate filter keeps them all
    words = " ".join(f"w{cid}x{i}" for i in range(30))
    return SimpleNamespace(id=cid, text=words, section="", page=None, document=doc)


def _local_retrieve(monkeypatch, bm25, cosines):
    async def fake_vector(chunks, query, out=None):
        ranked = sorted(cosines, key=cosines.get, reverse=True)
        if out is not None:
            out.update(cosines)
        return ranked, None, max(cosines.values()) if cosines else None

    monkeypatch.setattr(retrieve_mod, "_bm25", lambda db, q: bm25)
    monkeypatch.setattr(retrieve_mod, "_vector", fake_vector)
    chunks = [_chunk(i) for i in range(1, 11)]
    return asyncio.run(retrieve_mod.retrieve(_FakeDB(chunks), "q"))


def test_local_retrieval_cosine_cutoff(local, monkeypatch):
    monkeypatch.setattr(settings, "rag_min_cosine_no_rerank", 0.45)
    monkeypatch.setattr(settings, "rag_min_sources", 4)
    monkeypatch.setattr(settings, "rag_top_k", 6)
    # 5 chunks above the cutoff, 3 below; chunks 9, 10 are BM25-only (no cosine)
    cos = {1: 0.7, 2: 0.65, 3: 0.6, 4: 0.55, 5: 0.5, 6: 0.3, 7: 0.2, 8: 0.1}
    out = _local_retrieve(monkeypatch, [9, 10, 6], cos)
    assert {s["chunk_id"] for s in out["sources"]} == {1, 2, 3, 4, 5}  # was 6 sources, BM25-only ones included

    # an off-topic query: one chunk passes, the rest only fill up to rag_min_sources (RRF order)
    out = _local_retrieve(monkeypatch, [9, 10], {1: 0.5, 2: 0.3, 3: 0.2, 4: 0.1})
    ids = [s["chunk_id"] for s in out["sources"]]
    assert len(ids) == 4 and 1 in ids


def test_local_retrieval_keeps_the_top_dense_hits_of_another_language(local, monkeypatch):
    # issue #1: a zh-TW question; BM25 finds only zh-TW kit chunks (5-8), which bge-m3 also ranks fairly
    # high, while the English timeline (1-3) is bge-m3's top 3. A summed RRF put 5-8 first and dropped 1-3.
    monkeypatch.setattr(settings, "rag_min_cosine_no_rerank", 0.45)
    monkeypatch.setattr(settings, "rag_top_k", 6)
    cos = {1: 0.62, 2: 0.62, 3: 0.61, 5: 0.60, 6: 0.57, 7: 0.55, 8: 0.53}
    ids = [s["chunk_id"] for s in _local_retrieve(monkeypatch, [5, 6, 7, 8], cos)["sources"]]
    assert ids[0] == 1 and {1, 2, 3} <= set(ids)
    assert retrieve_mod._interleave([1, 2, 3], [5, 1, 6]) == [1, 5, 2, 3, 6]


def test_local_retrieval_without_cosines_is_not_cut(local, monkeypatch):
    monkeypatch.setattr(settings, "rag_top_k", 6)
    out = _local_retrieve(monkeypatch, [1, 2, 3, 4, 5, 6, 7], {})  # embedding failed: BM25 alone
    assert len(out["sources"]) == 6


def test_code_rule_note_wording():
    from app.tutor.output_check import CheckResult

    def note(lines, definition, limit=10):
        return pipeline.code_rule_note(CheckResult(False, 3, limit, lines, definition))

    assert note(14, False).startswith("the draft has 14 code lines but at most 10")
    both = note(14, True)
    assert "but at most 10" in both and "it also writes a complete class" in both
    only_def = note(9, True)
    assert "but at most" not in only_def and only_def.startswith("the draft writes a complete class")
    assert "allows no code at all" in note(3, False, limit=0)


def test_blocked_attempts_lists_a_draft_once():
    attempts = [
        {"passed": False, "reasons": ["too much code"], "code_lines": 14, "draft": "A"},
        {"passed": False, "reasons": ["too much code"], "code_lines": 14, "draft": "B"},
        {"passed": True, "reasons": [], "code_lines": 3, "draft": "B", "replaced_by": "rewriter",
         "critic_issues": {"verdict": "rewrite"}},
    ]
    out = pipeline.blocked_attempts(attempts)
    assert [b["draft"] for b in out] == ["A", "B"]
    assert out[1]["blocked_by"] == "output_check" and out[1]["then_rewritten_by_critic"] == {"verdict": "rewrite"}
    # a critic rewrite of a draft that passed the output check is still listed as blocked by the critic
    out = pipeline.blocked_attempts([{"passed": True, "reasons": [], "draft": "C"},
                                     {"passed": True, "reasons": [], "draft": "C", "replaced_by": "rewriter",
                                      "critic_issues": {}}])
    assert [(b["draft"], b["blocked_by"]) for b in out] == [("C", "critic")]


@pytest.mark.parametrize("enabled", [True, False])
def test_before_after_switches_in_a_turn(client, monkeypatch, enabled):
    """auto_tier_enabled / turn_plan_enabled off: the planner still runs, but neither moves the tier nor
    adds the TURN PLAN block (the Stage 1 BASIC behaviour, for the before/after evaluation)."""
    from app.tutor.analyzer import TurnAnalysis

    prompts = []

    async def fake_chat(messages, **_kw):
        prompts.append(messages[-1]["content"])
        return HINT if len(prompts) == 1 else "Count the crack pixels per image first. Which class is rarest?"

    async def stuck_plan(*_a, **_k):
        return TurnAnalysis("solve", False, "", True, stuck=True, next_step="count pixels per class")

    monkeypatch.setattr(settings, "auto_tier_enabled", enabled)
    monkeypatch.setattr(settings, "turn_plan_enabled", enabled)
    monkeypatch.setattr(pipeline, "chat", fake_chat)
    monkeypatch.setattr(pipeline, "analyze_turn", stuck_plan)
    tid = client.post("/api/threads", json={"lang": "en"}).json()["id"]
    post = lambda msg: _events(client.post(  # noqa: E731
        f"/api/threads/{tid}/turn", json={"action": "ask", "message": msg, "stage": "data", "lang": "en"}))
    post("My model ignores the rare class.")
    answer = post("Still the same, I don't get it.")["answer"]

    assert answer["tier"] == (2 if enabled else 1)
    assert ("TURN PLAN" in prompts[-1]) is enabled
