"""Web search through Tavily (https://docs.tavily.com), used only when the
student turns it on. Results are EXTERNAL context: unofficial, unverified,
cited as [W#] with their links, never used for competition facts.

Results are cached in memory for an hour so a "More hints" on the same
question does not spend another credit (free plan: 1,000 credits/month).
"""

import time

import httpx

from app.config import settings


class WebSearchError(RuntimeError):
    pass


_CACHE: dict[str, tuple[float, list[dict]]] = {}
_TTL = 3600


def available() -> bool:
    return bool(settings.tavily_api_key)


async def web_search(query: str) -> list[dict]:
    """Returns [{title, url, content}] (content is a cleaned snippet)."""
    if not available():
        raise WebSearchError("web search is not configured (set AITA_TAVILY_API_KEY in backend/.env)")
    key = query.strip().lower()
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < _TTL:
        return hit[1]
    try:
        async with httpx.AsyncClient(timeout=settings.web_timeout_seconds) as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                headers={"Authorization": f"Bearer {settings.tavily_api_key}"},
                json={
                    "query": query[:400],
                    "search_depth": settings.web_search_depth,
                    "max_results": settings.web_max_results,
                    "include_answer": False,
                },
            )
    except httpx.HTTPError as exc:
        raise WebSearchError(f"web search unreachable: {exc}") from exc
    if resp.status_code in (401, 403):
        raise WebSearchError("web search key rejected (check AITA_TAVILY_API_KEY)")
    if resp.status_code == 429 or resp.status_code == 432:
        raise WebSearchError("web search quota or rate limit reached")
    if resp.status_code >= 400:
        raise WebSearchError(f"web search error {resp.status_code}: {resp.text[:200]}")
    results = [
        {"title": r.get("title") or r.get("url", ""), "url": r["url"], "content": (r.get("content") or "")[:1200]}
        for r in resp.json().get("results", [])
        if r.get("url")
    ]
    _CACHE[key] = (time.time(), results)
    return results
