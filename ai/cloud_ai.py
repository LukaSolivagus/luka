"""LUKA — bulut yapay zekâ.

İnternet varken daha güçlü modelleri kullanır.
API anahtarı `.env`'den okunur (settings.CLOUD_AI_API_KEY); anahtar yoksa kullanılamaz.
"""
from __future__ import annotations

from config import settings

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None  # type: ignore[assignment]


class CloudAI:
    """OpenAI uyumlu `/chat/completions` arayüzünü kullanan genel istemci."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout: float = 45.0,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.CLOUD_AI_API_KEY
        self.model = model or settings.CLOUD_AI_MODEL
        self.base_url = (base_url or settings.CLOUD_AI_BASE_URL).rstrip("/")
        self.timeout = timeout

    def available(self) -> bool:
        return bool(httpx is not None and self.api_key and self.model)

    def ask(self, prompt: str, system: str | None = None) -> str | None:
        """Yanıt üret. Anahtar yok / internet yok / hata → None."""
        if not self.available():
            return None
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        try:
            r = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "messages": messages},
                timeout=self.timeout,
            )
            r.raise_for_status()
            data = r.json()
            return (data["choices"][0]["message"]["content"] or "").strip() or None
        except Exception:
            return None
