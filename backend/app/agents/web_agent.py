from __future__ import annotations

import re
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from app.config import settings


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def run(state: dict) -> dict:
    if not state.get("need_web"):
        message = {
            "agent": "Web Agent",
            "title": "Web lookup skipped",
            "content": "Local RAG context was strong enough, so no web fetch was needed.",
            "status": "done",
            "metadata": {},
        }
        return {"web_context": [], "messages": state.get("messages", []) + [message]}

    if not settings.web_search_enabled:
        message = {
            "agent": "Web Agent",
            "title": "Web lookup disabled",
            "content": "WEB_SEARCH_ENABLED=false. Set it to true in backend/.env when you want live web enrichment.",
            "status": "warning",
            "metadata": {},
        }
        return {"web_context": [], "messages": state.get("messages", []) + [message]}

    query = state.get("query", "")
    url = f"https://duckduckgo.com/html/?q={quote_plus(query)}"
    contexts: list[dict] = []
    try:
        with httpx.Client(timeout=10, headers={"User-Agent": "Mozilla/5.0"}) as client:
            html = client.get(url).text
        soup = BeautifulSoup(html, "html.parser")
        for result in soup.select(".result")[:5]:
            title = _clean(result.select_one(".result__title").get_text(" ") if result.select_one(".result__title") else "")
            snippet = _clean(result.select_one(".result__snippet").get_text(" ") if result.select_one(".result__snippet") else "")
            link_tag = result.select_one("a.result__a")
            href = link_tag.get("href") if link_tag else ""
            if title or snippet:
                contexts.append({"title": title, "snippet": snippet, "url": href, "source": "web"})
    except Exception as exc:
        message = {
            "agent": "Web Agent",
            "title": "Web lookup failed",
            "content": f"Could not fetch web results: {exc}",
            "status": "error",
            "metadata": {},
        }
        return {"web_context": [], "messages": state.get("messages", []) + [message]}

    message = {
        "agent": "Web Agent",
        "title": "Fresh external context",
        "content": f"Fetched {len(contexts)} web snippets for weak local context.",
        "status": "done" if contexts else "warning",
        "metadata": {"count": len(contexts)},
    }
    return {"web_context": contexts, "messages": state.get("messages", []) + [message]}
