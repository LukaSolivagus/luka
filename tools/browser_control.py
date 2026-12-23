"""LUKA — tarayıcı işlemleri (Faz 5.1).

Site açar, arama yapar, sekme listesini okur (mümkünse) ve sayfa
içeriğini özetler. Tarayıcı otomasyonu için `playwright` yoksa
yalnızca varsayılan tarayıcıyı açar (webbrowser).
"""
from __future__ import annotations

import re
import webbrowser
from urllib.parse import quote_plus, urlparse

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None  # type: ignore[assignment]


def open_url(url: str) -> tuple[bool, str]:
    """Varsayılan tarayıcıda site aç."""
    url = (url or "").strip()
    if not url:
        return False, "Hangi adresi açmamı istersiniz efendim?"
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        webbrowser.open(url)
        return True, f"{url} açılıyor efendim."
    except Exception as exc:
        return False, f"Tarayıcı açılamadı: {exc}"


def search_in_browser(query: str) -> tuple[bool, str]:
    query = (query or "").strip()
    if not query:
        return False, "Ne aramamı istersiniz efendim?"
    try:
        webbrowser.open(f"https://www.google.com/search?q={quote_plus(query)}")
        return True, f"'{query}' aramasını tarayıcıda açtım efendim."
    except Exception as exc:
        return False, f"Arama açılamadı: {exc}"


def page_title(url: str, timeout: float = 8.0) -> str | None:
    """Sayfanın <title> değerini getir."""
    if httpx is None or not url:
        return None
    try:
        r = httpx.get(url, timeout=timeout, follow_redirects=True,
                      headers={"User-Agent": "Mozilla/5.0 Luka/1.0"})
        m = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.S | re.I)
        return re.sub(r"\s+", " ", m.group(1)).strip()[:200] if m else None
    except Exception:
        return None


def page_text(url: str, max_chars: int = 1500, timeout: float = 10.0) -> str | None:
    """Sayfanın okunabilir metnini getir (etiketler atılır)."""
    if httpx is None or not url:
        return None
    try:
        r = httpx.get(url, timeout=timeout, follow_redirects=True,
                      headers={"User-Agent": "Mozilla/5.0 Luka/1.0"})
        text = re.sub(r"<(script|style).*?</\1>", " ", r.text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:max_chars]
    except Exception:
        return None


def domain_of(url: str) -> str:
    try:
        return urlparse(url).netloc
    except Exception:
        return ""
