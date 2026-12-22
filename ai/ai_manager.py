"""LUKA — yapay zekâ yöneticisi (Faz 3).

Görev:
  * yerel (Ollama) ve bulut sağlayıcıları arasında akıllı seçim yapmak (model_router),
  * bağlantı kesildiğinde/hatada diğerine düşmek (fallback),
  * konuşma geçmişini kontrollü biçimde modele aktarmak,
  * cevabı temizleyip (response_handler) geri döndürmek.

Tek arayüz: `answer(prompt)`.
"""
from __future__ import annotations

from typing import Any

from config import permissions, settings
from ai import model_router, prompts, response_handler
from ai.cloud_ai import CloudAI
from ai.local_ai import LocalAI

SYSTEM_PROMPT = prompts.SYSTEM_PROMPT

# Sırayla denenecek yerel modeller (ilki ana model)
PREFERRED_MODELS = ("llama3.2", "qwen3.5", "llama3")

MAX_HISTORY = 8


class AIManager:
    def __init__(
        self,
        local: Any | None = None,
        cloud: Any | None = None,
        enabled: bool | None = None,
        allow_cloud: bool = True,
        timeout: float = 60.0,
        history: list[dict[str, str]] | None = None,
    ) -> None:
        self.local = local if local is not None else LocalAI()
        self.cloud = cloud if cloud is not None else CloudAI()
        self.enabled = settings.AI_ENABLED if enabled is None else enabled
        self.allow_cloud = allow_cloud
        self.timeout = timeout
        self.last_provider: str | None = None
        self.last_reason: str | None = None
        self.history: list[dict[str, str]] = history if history is not None else []

    # --- model seçimi --------------------------------------------------------
    def _candidate_models(self) -> list[str]:
        installed = self.local.models()
        if not installed:
            return []
        ordered: list[str] = []
        for pref in PREFERRED_MODELS:
            for name in installed:
                if (name == pref or name.startswith(pref + ":")) and name not in ordered:
                    ordered.append(name)
        for name in installed:
            if name not in ordered:
                ordered.append(name)
        return ordered

    def status(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "local": bool(self.enabled and self.local.available()),
            "cloud": bool(self.enabled and self.cloud.available()),
        }

    # --- geçmiş ---------------------------------------------------------------
    def remember(self, role: str, content: str) -> None:
        """Konuşma geçmişine bir mesaj ekle (son MAX_HISTORY tutulur)."""
        if not content:
            return
        self.history.append({"role": role, "content": content})
        if len(self.history) > MAX_HISTORY * 2:
            self.history = self.history[-MAX_HISTORY * 2:]

    def clear_history(self) -> None:
        self.history.clear()

    # --- yanıt ---------------------------------------------------------------
    def _ask_local(self, prompt: str, system: str | None = None) -> str | None:
        """Yerel modelleri sırayla dene. Geçmiş varsa mesaj biçimine çevrilir."""
        if not self.local.available():
            return None
        for model in self._candidate_models()[:3]:
            self.local.model = model
            try:
                if self.history and hasattr(self.local, "chat"):
                    reply = self.local.chat(
                        prompts.build_messages(self.history, prompt, system or prompts.CONTEXT_PROMPT),
                        timeout=self.timeout,
                    )
                else:
                    reply = self.local.ask(prompt, system=system or SYSTEM_PROMPT, timeout=self.timeout)
            except Exception:
                reply = None
            cleaned = response_handler.finalize(reply)
            if cleaned:
                return cleaned
        return None

    def _ask_cloud(self, prompt: str, system: str | None = None) -> str | None:
        if not (self.allow_cloud and self.cloud.available()):
            return None
        try:
            if not permissions.needs_confirmation("ai", "cloud"):
                return None
            reply = self.cloud.ask(prompt, system=system or SYSTEM_PROMPT)
        except Exception:
            return None
        return response_handler.finalize(reply)

    def answer(self, prompt: str) -> str:
        """Göreve ve bağlantıya göre yerel/bulut seç, cevabı temizle."""
        if not self.enabled:
            return prompts.MESSAGES["disabled"]

        local_ok = bool(self.local.available())
        cloud_ok = bool(self.allow_cloud and self.cloud.available())
        online = model_router.is_online() if (cloud_ok and not local_ok) else True
        decision = model_router.choose(prompt, local_ok=local_ok, cloud_ok=cloud_ok, online=online)
        self.last_reason = decision.reason

        reply: str | None = None
        if decision.provider == "local":
            reply = self._ask_local(prompt)
            if reply:
                self.last_provider = "local"
        elif decision.provider == "cloud":
            reply = self._ask_cloud(prompt)
            if reply:
                self.last_provider = "cloud"
            else:
                # bulut başarısız → yerele düş
                reply = self._ask_local(prompt)
                if reply:
                    self.last_provider = "local"
                    self.last_reason = "bulut başarısız → yerel"

        if not reply:
            # son çare: yerel hâlâ denenmediyse dene
            reply = self._ask_local(prompt)
            if reply:
                self.last_provider = "local"

        if reply:
            self.remember("user", prompt)
            self.remember("assistant", reply)
            return reply

        self.last_provider = None
        return prompts.MESSAGES["no_provider"]

    # --- sesli ---------------------------------------------------------------
    def answer_voice(self, prompt: str) -> str:
        """Sesli okumaya uygun kısa yanıt."""
        raw = self.answer(prompt)
        short = response_handler.for_voice(raw)
        return short or raw
