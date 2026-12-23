"""LUKA — web arama.

DuckDuckGo'nun hafif JSON uç noktası çoğu zaman boş döndüğü için sıra:
  1) DuckDuckGo Instant Answer (kısa özet)
  2) Bing HTML sonuçları (başlık + özet + adres)
  3) Google HTML sonuçları (yedek)
Sonucu yorumlamak AI'nın işi; burası yalnızca veri getirir.
"""
from __future__ import annotations

import html
import re

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None  # type: ignore[assignment]

_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
_HEADERS = {"User-Agent": _UA, "Accept-Language": "tr-TR,tr;q=0.9"}


def _clean(text: str) -> str:
    text = re.sub(r"<.*?>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _duckduckgo(query: str, limit: int, timeout: float) -> list[dict[str, str]]:
    try:
        r = httpx.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=timeout,
            headers=_HEADERS,
        )
        r.raise_for_status()
        data = r.json()
    except Exception:
        return []

    results: list[dict[str, str]] = []
    if data.get("AbstractText"):
        results.append({"title": data.get("Heading", query),
                        "text": data["AbstractText"],
                        "url": data.get("AbstractURL", "")})
    for topic in data.get("RelatedTopics", []):
        if "Text" in topic and len(results) < limit:
            results.append({"title": topic["Text"].split(" - ")[0],
                            "text": topic["Text"],
                            "url": topic.get("FirstURL", "")})
    return results[:limit]


def _bing(query: str, limit: int, timeout: float) -> list[dict[str, str]]:
    try:
        r = httpx.get("https://www.bing.com/search",
                      params={"q": query, "setlang": "tr"},
                      timeout=timeout, headers=_HEADERS)
        r.raise_for_status()
        body = r.text
    except Exception:
        return []

    out: list[dict[str, str]] = []
    for item in re.findall(r'<li class="b_algo".*?</li>', body, re.S):
        title_m = re.search(r"<h2.*?</h2>", item, re.S)
        if not title_m:
            continue
        title = _clean(title_m.group(0))
        # özet: başlık dışındaki metin
        snippet = _clean(item.replace(title_m.group(0), " "))
        url_m = re.search(r'href="(https?://[^"]+)"', item)
        out.append({"title": title, "text": snippet,
                    "url": url_m.group(1) if url_m else ""})
        if len(out) >= limit:
            break
    return out


def _google(query: str, limit: int, timeout: float) -> list[dict[str, str]]:
    try:
        r = httpx.get("https://www.google.com/search",
                      params={"q": query, "hl": "tr"},
                      timeout=timeout, headers=_HEADERS)
        r.raise_for_status()
        body = r.text
    except Exception:
        return []

    out: list[dict[str, str]] = []
    for m in re.finditer(r"<h3[^>]*>(.*?)</h3>(.{0,600}?)(?=<h3|</div></div>|$)", body, re.S):
        title = _clean(m.group(1))
        snippet = _clean(m.group(2))
        if not title:
            continue
        out.append({"title": title, "text": f"{title} — {snippet}"[:300], "url": ""})
        if len(out) >= limit:
            break
    return out


def search(query: str, limit: int = 5, timeout: float = 8.0) -> list[dict[str, str]]:
    if not (query or "").strip() or httpx is None:
        return []
    results = _duckduckgo(query, limit, timeout)
    if results:
        return results
    # Bing bazen alakasız sonuç döndürüyor; iki kaynağı birleştir ve
    # sorgu kelimelerini içerenleri öne al.
    results = _bing(query, limit, timeout) + _google(query, limit, timeout)
    if not results:
        return []
    words = [w.lower() for w in re.findall(r"\w+", query) if len(w) > 2]

    def relevance(item: dict[str, str]) -> int:
        text = f"{item.get('title', '')} {item.get('text', '')}".lower()
        return sum(1 for w in words if w in text)

    results.sort(key=relevance, reverse=True)
    if words and relevance(results[0]) == 0:
        return []
    return results[:limit]


def open_in_browser(query: str) -> bool:
    """Aramayı varsayılan tarayıcıda açar (sonuç bulunamazsa kullanılır)."""
    import webbrowser
    from urllib.parse import quote_plus

    try:
        webbrowser.open(f"https://www.google.com/search?q={quote_plus(query)}")
        return True
    except Exception:
        return False


def search_text(query: str, limit: int = 3) -> str:
    results = search(query, limit=limit)
    if not results:
        return ("Arama servisinden sonuç alamadım efendim. "
                f"Aramayı tarayıcıda açmamı ister misiniz? ({query})")
    lines = []
    for r in results[:limit]:
        text = (r.get("text") or "").strip()
        if len(text) > 220:
            text = text[:217] + "..."
        lines.append(f"- {text}")
    return "İnternette bulduklarım:\n" + "\n".join(lines)
