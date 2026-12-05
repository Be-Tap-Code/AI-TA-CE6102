"""OpenAI-compatible chat client for Qwen3 on vLLM.

Extracted from StudyMate's rewrite.py. Non-streaming on purpose: cloudflared
quick tunnels do not carry SSE, and the tutor must check the whole reply
before the student sees it anyway.
"""

import asyncio
import json
import re

import httpx

from app.config import settings
from app.endpoint import EndpointResolver, EndpointUnavailable, auth_headers, llm_endpoint


class LLMError(RuntimeError):
    pass


_THINK_RE = re.compile(r"<think>.*?</think>", re.S)


async def chat(
    messages: list[dict],
    *,
    max_tokens: int | None = None,
    temperature: float | None = None,
    thinking: bool = False,
    endpoint: EndpointResolver = llm_endpoint,
) -> str:
    payload = {
        "model": settings.llm_model_name,
        "messages": messages,
        "max_tokens": max_tokens or settings.llm_max_tokens,
        "temperature": settings.llm_temperature if temperature is None else temperature,
        # Qwen3 thinks by default; the tutor wants direct, short replies.
        "chat_template_kwargs": {"enable_thinking": thinking},
    }
    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            base = await endpoint.get(force_refresh=attempt > 0)
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                resp = await client.post(f"{base}/v1/chat/completions", json=payload, headers=auth_headers())
            if resp.status_code >= 400:
                raise LLMError(f"LLM error {resp.status_code}: {resp.text[:300]}")
            content = resp.json()["choices"][0]["message"]["content"] or ""
            return _THINK_RE.sub("", content).strip()
        except (httpx.TransportError, httpx.TimeoutException) as exc:
            last_exc = exc  # tunnel URL may have changed: refresh and retry once
            await asyncio.sleep(1.0)
        except EndpointUnavailable as exc:
            raise LLMError(str(exc)) from exc
        except (KeyError, IndexError, ValueError) as exc:
            raise LLMError(f"Bad LLM response: {exc}") from exc
    raise LLMError(f"LLM unreachable: {last_exc}")


def parse_json_reply(raw: str) -> dict:
    try:
        return json.loads(raw[raw.index("{") : raw.rindex("}") + 1])
    except (ValueError, json.JSONDecodeError) as exc:
        raise LLMError(f"Could not parse JSON from LLM: {raw[:200]}") from exc
