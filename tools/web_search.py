"""LUKA — web arama.

İnternet varken DuckDuckGo'nun hafif uç noktasından sonuç özeti döndürür.
Sonucu yorumlamak AI'nın işi; burası yalnızca veri getirir.
"""
from __future__ import annotations

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None  # type: ignore[assignment]


def search(query: str, limit: int = 5, timeout: float = 8.0) -> list[dict[str, str]]:
    if not query.strip() or httpx is None:
        return []
    try:
        r = httpx.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=timeout,
            headers={"User-Agent": "Luka/1.0"},
        )
        r.raise_for_status()
        data = r.json()
    except Exception:
        return []

    results: list[dict[str, str]] = []
    if data.get("AbstractText"):
        results.append({"title": data.get("Heading", query), "text": data["AbstractText"], "url": data.get("AbstractURL", "")})
    for topic in data.get("RelatedTopics", []):
        if "Text" in topic and len(results) < limit:
            results.append({"title": topic["Text"].split(" - ")[0], "text": topic["Text"], "url": topic.get("FirstURL", "")})
    return results[:limit]


def search_text(query: str, limit: int = 3) -> str:
    results = search(query, limit=limit)
    if not results:
        return "Sonuç bulamadım ya da internet bağlantısı yok."
    return "\n".join(f"- {r['text']}" for r in results)
