from __future__ import annotations

import httpx

from .config import settings


TAVILY_URL = "https://api.tavily.com/search"


def web_search(query: str, max_results: int = 5) -> dict:
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")
    if len(query) > 2000:
        raise ValueError("Search query is too long (maximum 2,000 characters).")
    if not settings.tavily_api_key:
        raise RuntimeError("Web search is not configured. Add TAVILY_API_KEY to your local .env.")
    max_results = max(1, min(int(max_results), 10))
    response = httpx.post(
        TAVILY_URL,
        json={
            "api_key": settings.tavily_api_key,
            "query": query,
            "search_depth": "advanced",
            "max_results": max_results,
            "include_answer": False,
            "include_raw_content": False,
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    results = [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "content": item.get("content", ""),
            "score": item.get("score"),
            "published_date": item.get("published_date"),
        }
        for item in data.get("results", [])
    ]
    return {"query": query, "results": results, "source": "Tavily"}
