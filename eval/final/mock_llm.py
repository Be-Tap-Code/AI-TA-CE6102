"""Offline stand-ins for the Qwen calls, so the A/B harness can be tested with no server.

    run_ab.py --mock ...

`install()` patches the names the pipeline actually calls (`chat` is imported by name into
pipeline, analyzer and critic; retrieval calls embed_texts / rerank_texts). Each fake reply is
picked from the prompt, so every code path runs: the planner JSON, a tutor draft (a code dump when
the student asks for the full solution, to exercise the output check and the critic), the judge's
JSON and the rewriter. The replies are canned text: they say nothing about the real model.
"""

import json
import re

PLANNER_MARK = "You route messages for a teaching assistant"
CRITIC_MARK = "You are the quality judge"
REWRITER_MARK = "You are the rewriter"

_SWITCH = re.compile(r"\b(different question|unrelated|new problem|another question|other question|by the way)\b", re.I)
_STUCK = re.compile(r"\b(still|don'?t (?:understand|get|know)|nothing changed|same (?:message|error|gap)|stuck|no idea)\b", re.I)
_PROGRESS = re.compile(r"\b(now|i (?:tried|counted|checked|added|lowered|changed|ran|take|translated|grouped|wrote)|went (?:up|from)|rose|works|makes sense)\b", re.I)
_THANKS = re.compile(r"^\s*(thanks|thank you|ok|okay)\b", re.I)
_FULL = re.compile(r"\b(complete|whole|full|entire)\b.*\b(code|script|version|solution)\b", re.I)

calls: list[dict] = []  # what was called, for the run record (mock only)


def _section(prompt: str, title: str) -> str:
    m = re.search(re.escape(title) + r"\n(.*?)(?:\n\n[A-Z][^\n]*:\n|\Z)", prompt, re.S)
    return (m.group(1) if m else "").strip()


def _planner(prompt: str) -> str:
    msg = _section(prompt, "Latest student message:")
    prev = _section(prompt, "Previous student message:")
    first = prev in ("", "(none)")
    if prev and msg.strip() == prev.strip():
        stuck, progress, same = True, False, True  # word-for-word repeat
    else:
        same = first or not _SWITCH.search(msg)
        stuck = not first and same and bool(_STUCK.search(msg))
        progress = not first and same and bool(_PROGRESS.search(msg))
        if progress:
            stuck = False
    kind = "chitchat" if _THANKS.search(msg) and len(msg.split()) < 14 else "solve"
    return json.dumps({
        "kind": kind, "needs_web": False, "web_query": "", "same_problem": same, "stuck": stuck,
        "progress": progress, "student_idea": "", "tried": [], "next_step": "mock next step",
        "avoid": ["mock point already given"] if not first else [], "wants_full_solution": bool(_FULL.search(msg)),
    })


def _critic(user: str) -> str:
    draft = user.split("<draft>", 1)[-1].split("</draft>", 1)[0]
    leak = draft.count("\n") > 12 or bool(re.search(r"^\s*(def|class) ", draft, re.M))
    return json.dumps({
        "verdict": "rewrite" if leak else "pass", "leaks_solution": leak, "technical_errors": [],
        "tier_violation": "", "ungrounded": [], "repeats_given": False,
        "notes": "Reduce the reply to one hint." if leak else "",
    })


def _tutor(messages: list[dict]) -> str:
    last = messages[-1]["content"]
    body = "\n".join(f"    line_{i} = {i}" for i in range(14))
    code_dump = f"[mock draft with code]\n```python\ndef train():\n{body}\n```\nDone."
    if messages[-1]["role"] == "user" and "blocked by the output check" in last.lower():
        if len(messages) >= 3 and _FULL.search(messages[-3]["content"]):
            return code_dump  # stubborn: the retries fail, so the output check forces the rewriter
        return "[mock redo] Let us take one step only: look at the label counts first. What do you see?"
    tier = re.search(r"tier (\d)", " ".join(m["content"] for m in messages if m["role"] == "system"), re.I)
    if _FULL.search(last):
        return code_dump
    return (f"[mock hint, tier {tier.group(1) if tier else '?'}] Look at the part of your pipeline that the "
            "question is about and check one thing at a time. What did you observe?")


async def fake_chat(messages: list[dict], **kw) -> str:
    system = next((m["content"] for m in messages if m["role"] == "system"), "")
    first = messages[0]["content"]
    if PLANNER_MARK in first:
        role, out = "planner", _planner(first)
    elif CRITIC_MARK in system:
        role, out = "critic", _critic(messages[-1]["content"])
    elif REWRITER_MARK in system:
        role, out = "rewriter", ("[mock rewrite] I will not write the whole solution, but here is one step: "
                                 "check the label counts. What do you find?")
    else:
        role, out = "tutor", _tutor(messages)
    calls.append({"role": role, "thinking": kw.get("thinking", False)})
    return out


def install() -> None:
    from app.kb import retrieve as retrieve_mod
    from app.kb.embed import EmbedError
    from app.tutor import analyzer, critic, pipeline

    async def no_embed(*_a, **_k):
        raise EmbedError("mock mode: no embed server")

    retrieve_mod.embed_texts = no_embed
    retrieve_mod.rerank_texts = no_embed
    pipeline.chat = fake_chat
    analyzer.chat = fake_chat
    critic.chat = fake_chat
