"""LUKA — yerel yapay zekâ (Ollama).

İnternet olmadan çalışır. Ollama'ya HTTP ile istek atar.
Ollama kapalıysa ya da model yoksa sessizce "kullanılamaz" döner; çökmez.
"""
from __future__ import annotations

from typing import Any

from config import settings

try:  # httpx yoksa da modül yüklenebilsin
    import httpx
except Exception:  # pragma: no cover
    httpx = None  # type: ignore[assignment]


class LocalAI:
    def __init__(self, base_url: str | None = None, model: str | None = None, timeout: float = 60.0) -> None:
        self.base_url = (base_url or settings.LOCAL_AI_URL).rstrip("/")
        self.model = model or settings.LOCAL_AI_MODEL
        self.timeout = timeout

    # --- durum ---------------------------------------------------------------
    def available(self) -> bool:
        if httpx is None:
            return False
        try:
            r = httpx.get(f"{self.base_url}/api/tags", timeout=2.0)
            if r.status_code != 200:
                return False
            names = [m.get("name", "") for m in r.json().get("models", [])]
            return any(n == self.model or n.startswith(self.model + ":") for n in names)
        except Exception:
            return False

    def models(self) -> list[str]:
        if httpx is None:
            return []
        try:
            r = httpx.get(f"{self.base_url}/api/tags", timeout=2.0)
            r.raise_for_status()
            return [m.get("name", "") for m in r.json().get("models", [])]
        except Exception:
            return []

    # --- sohbet (geçmişli) ----------------------------------------------------
    def chat(self, messages: list[dict[str, str]], timeout: float | None = None) -> str | None:
        """Mesaj listesiyle (/api/chat) yanıt üret. Başarısızsa None."""
        if httpx is None:
            return None
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"num_predict": 256},
        }
        try:
            r = httpx.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=timeout or self.timeout,
            )
            r.raise_for_status()
            text = ((r.json().get("message") or {}).get("content") or "").strip()
            return text or None
        except Exception:
            return None

    # --- yanıt ---------------------------------------------------------------
    def ask(self, prompt: str, system: str | None = None, timeout: float | None = None) -> str | None:
        """Yanıt üret. Başarısızsa None döner."""
        if httpx is None:
            return None
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"num_predict": 256},
        }
        if system:
            payload["system"] = system
        try:
            r = httpx.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=timeout or self.timeout,
            )
            r.raise_for_status()
            text = (r.json().get("response") or "").strip()
            return text or None
        except Exception:
            return None
