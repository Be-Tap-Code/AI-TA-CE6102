"""OpenAI-compatible chat client for Qwen3 on vLLM.

Extracted from StudyMate's rewrite.py. Non-streaming on purpose: cloudflared
quick tunnels do not carry SSE, and the tutor must check the whole reply
before the student sees it anyway.

Built-in reasoning: Qwen3 is a hybrid model; `thinking=True` turns on its
<think> phase through the chat template (no server flag needed). The reasoning
is split off here, kept in `last_reasoning` for logging, and never shown to the
student. If the thinking phase runs out of tokens the call is retried without it.

Local mode (AITA_PROVIDER=ollama): the same call goes to Ollama's /api/chat on
this PC. Its "think" flag switches Qwen3's thinking on or off, and the
reasoning comes back in message.thinking. The judge uses the same local model.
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


# set by tests to a httpx.MockTransport; None = real network
_transport: httpx.AsyncBaseTransport | None = None


def _ollama_payload(messages: list[dict], *, num_predict: int, temperature: float, thinking: bool,
                    sampling: dict | None = None) -> dict:
    return {
        "model": settings.ollama_llm_model,
        "messages": messages,
        "stream": False,
        "think": thinking,
        "keep_alive": settings.ollama_keep_alive,
        "options": {"temperature": temperature, "num_predict": num_predict, "num_ctx": settings.ollama_num_ctx}
        | (sampling or {}),
    }


async def _post_ollama(payload: dict) -> dict:
    """-> an OpenAI-style message dict (content + reasoning_content), like _post."""
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds, transport=_transport) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 400 and "think" in resp.text.lower() and payload.get("think") is not None:
                # an older Ollama or a model without thinking support: ask again without the flag
                payload = {k: v for k, v in payload.items() if k != "think"}
                resp = await client.post(url, json=payload)
    except (httpx.TransportError, httpx.TimeoutException) as exc:
        raise LLMError(f"Ollama unreachable at {settings.ollama_base_url} (is `ollama serve` running?): {exc}") from exc
    if resp.status_code == 404:
        raise LLMError(f"Ollama has no model {payload['model']!r}: run `ollama pull {payload['model']}`")
    if resp.status_code >= 400:
        raise LLMError(f"Ollama error {resp.status_code}: {resp.text[:300]}")
    try:
        data = resp.json()
        msg = data["message"]
    except (KeyError, ValueError) as exc:
        raise LLMError(f"Bad Ollama response: {exc}") from exc
    content = msg.get("content") or ""
    if data.get("done_reason") == "length" and payload.get("think") and not content.strip():
        content = "<think>"  # ran out of tokens while thinking: chat() retries without thinking
    return {"content": content, "reasoning_content": msg.get("thinking") or None}


async def chat(
    messages: list[dict],
    *,
    max_tokens: int | None = None,
    temperature: float | None = None,
    thinking: bool = False,
    endpoint: EndpointResolver = llm_endpoint,
) -> str:
    answer_tokens = max_tokens or settings.llm_max_tokens
    if settings.local:
        temp = settings.llm_temperature if temperature is None else temperature
        sampling = {"top_p": 0.95, "top_k": 20} if thinking else None
        message = await _post_ollama(_ollama_payload(
            messages, num_predict=answer_tokens + (settings.thinking_budget_tokens if thinking else 0),
            # same rule as the Kaggle branch below: Qwen3 thinking-mode sampling (0.6 unless set, never < 0.5)
            temperature=(0.6 if temperature is None else max(temperature, 0.5)) if thinking else temp,
            thinking=thinking, sampling=sampling,
        ))
        answer, reasoning, truncated = _split_reasoning(message)
        if thinking and (truncated or not answer):
            return await chat(messages, max_tokens=max_tokens, temperature=temperature, thinking=False)
        last_reasoning.set(reasoning)
        return answer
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
