"""Resolves the current public URL of a Kaggle-served model.

Adapted from StudyMate's kaggle_endpoint.py: each Kaggle kernel publishes its
cloudflared URL to an ntfy topic on startup (and "offline" on shutdown); we
read the latest message and cache it for a short TTL.
"""

import json
import time

import httpx

from app.config import settings


class EndpointUnavailable(RuntimeError):
    pass


class EndpointResolver:
    def __init__(self, name: str, topic: str, fixed_url: str = "") -> None:
        self.name = name
        self._topic = topic
        self._fixed_url = fixed_url.rstrip("/")
        self._cached_url: str | None = None
        self._cached_at = 0.0

    async def get(self, force_refresh: bool = False) -> str:
        if self._fixed_url:
            return self._fixed_url
        now = time.monotonic()
        age = now - self._cached_at
        fresh = self._cached_url and age < settings.endpoint_ttl_seconds
        if fresh and not force_refresh:
            return self._cached_url
        # retries force a refresh; at most one ntfy poll per 15 s per endpoint (ntfy answers 429 otherwise)
        if self._cached_url and force_refresh and age < 15:
            return self._cached_url
        self._cached_url = await self._fetch_latest()
        self._cached_at = now
        return self._cached_url

    async def _fetch_latest(self) -> str:
        if not self._topic:
            raise EndpointUnavailable(f"{self.name}: no ntfy topic configured (run scripts/kaggle_ctl.py up)")
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"https://ntfy.sh/{self._topic}/json", params={"poll": 1, "since": "24h"})
                resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise EndpointUnavailable(f"{self.name}: cannot reach ntfy ({exc})") from exc
        latest = None
        for line in resp.text.splitlines():
            if line.strip():
                payload = json.loads(line)
                if payload.get("event") == "message":
                    latest = (payload.get("message") or "").strip()
        if not latest or not latest.startswith("http"):
            raise EndpointUnavailable(f"{self.name}: server is offline (start it with scripts/kaggle_ctl.py up)")
        return latest.rstrip("/")


llm_endpoint = EndpointResolver("llm", settings.llm_ntfy_topic, settings.llm_base_url)
embed_endpoint = EndpointResolver("embed", settings.embed_ntfy_topic, settings.embed_base_url)
judge_endpoint = EndpointResolver("judge", settings.judge_ntfy_topic)


def auth_headers() -> dict:
    return {"Authorization": f"Bearer {settings.api_key}"} if settings.api_key else {}
