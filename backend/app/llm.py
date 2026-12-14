"""OpenAI-compatible chat client for Qwen3 on vLLM.

Extracted from StudyMate's rewrite.py. Non-streaming on purpose: cloudflared
quick tunnels do not carry SSE, and the tutor must check the whole reply
before the student sees it anyway.

Built-in reasoning: Qwen3 is a hybrid model; `thinking=True` turns on its
<think> phase through the chat template (no server flag needed). The reasoning
is split off here, kept in `last_reasoning` for logging, and never shown to the
student. If the thinking phase runs out of tokens the call is retried without it.
"""

import asyncio
import contextvars
import json
import re

import httpx

from app.config import settings
from app.endpoint import EndpointResolver, EndpointUnavailable, auth_headers, llm_endpoint


class LLMError(RuntimeError):
    pass


_THINK_RE = re.compile(r"<think>(.*?)</think>", re.S)
# reasoning of the latest chat() call in this task (for the conversation log)
last_reasoning: contextvars.ContextVar[str | None] = contextvars.ContextVar("last_reasoning", default=None)


def _split_reasoning(message: dict) -> tuple[str, str | None, bool]:
    """-> (answer, reasoning, truncated). Handles both raw <think> text in `content`
    and a server-side reasoning parser (`reasoning_content`)."""
    content = message.get("content") or ""
    reasoning = message.get("reasoning_content")
    found = _THINK_RE.findall(content)
    if found:
        reasoning = "\n".join(found).strip()
        content = _THINK_RE.sub("", content)
    truncated = "<think>" in content  # opened but never closed: ran out of tokens while thinking
    return content.strip(), reasoning, truncated


async def _post(payload: dict, endpoint: EndpointResolver) -> dict:
    last_exc: Exception | None = None
    # Transport errors (incl. DNS 'getaddrinfo failed' right after a tunnel
    # restart) and tunnel 5xx are retried with backoff, re-reading the URL from ntfy.
    attempts = 4
    for attempt in range(attempts):
        try:
            base = await endpoint.get(force_refresh=attempt > 0)
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                resp = await client.post(f"{base}/v1/chat/completions", json=payload, headers=auth_headers())
            if resp.status_code in (502, 503, 504, 530) and attempt + 1 < attempts:
                last_exc = LLMError(f"tunnel returned {resp.status_code}")
                await asyncio.sleep(2.0 * 2**attempt)
                continue
            if resp.status_code >= 400:
                raise LLMError(f"LLM error {resp.status_code}: {resp.text[:300]}")
            return resp.json()["choices"][0]["message"]
        except (httpx.TransportError, httpx.TimeoutException) as exc:
            last_exc = exc
            if attempt + 1 < attempts:
                await asyncio.sleep(2.0 * 2**attempt)
        except EndpointUnavailable as exc:
            raise LLMError(str(exc)) from exc
        except (KeyError, IndexError, ValueError) as exc:
            raise LLMError(f"Bad LLM response: {exc}") from exc
    raise LLMError(f"LLM unreachable: {last_exc}")


async def chat(
    messages: list[dict],
    *,
    max_tokens: int | None = None,
    temperature: float | None = None,
    thinking: bool = False,
    endpoint: EndpointResolver = llm_endpoint,
) -> str:
    answer_tokens = max_tokens or settings.llm_max_tokens
    payload = {
        "model": settings.llm_model_name,
        "messages": messages,
        "max_tokens": answer_tokens + (settings.thinking_budget_tokens if thinking else 0),
        "chat_template_kwargs": {"enable_thinking": thinking},
    }
    if thinking:
        # Qwen3 thinking-mode sampling (greedy decoding makes it loop)
        payload |= {"temperature": 0.6 if temperature is None else max(temperature, 0.5), "top_p": 0.95, "top_k": 20}
    else:
        payload["temperature"] = settings.llm_temperature if temperature is None else temperature
    message = await _post(payload, endpoint)
    answer, reasoning, truncated = _split_reasoning(message)
    if thinking and (truncated or not answer):
        # the thinking phase used up the budget: answer without it rather than fail
        return await chat(messages, max_tokens=max_tokens, temperature=temperature, thinking=False, endpoint=endpoint)
    last_reasoning.set(reasoning)
    return answer


def parse_json_reply(raw: str) -> dict:
    try:
        return json.loads(raw[raw.index("{") : raw.rindex("}") + 1])
    except (ValueError, json.JSONDecodeError) as exc:
        raise LLMError(f"Could not parse JSON from LLM: {raw[:200]}") from exc
