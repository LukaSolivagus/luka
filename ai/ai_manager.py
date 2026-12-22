"""LUKA — yapay zekâ yöneticisi.

Yerel ve bulut sağlayıcıları arasında seçim yapar, yedekleme (fallback) uygular.
Tek arayüz: `answer(prompt)`.

Yerel model listesi birden fazla model içeriyorsa, ilk yanıt vermeyen
(ya da çok yavaş kalan) modelin ardından sıradaki denenir.
"""
from __future__ import annotations

from typing import Any

from config import permissions, settings
from ai.cloud_ai import CloudAI
from ai.local_ai import LocalAI

SYSTEM_PROMPT = (
    "Sen Luka adlı bir kişisel asistansın. Kısa, net ve Türkçe yanıt ver. "
    "Bilmediğin şeyi uydurma."
)

# Sırayla denenecek yerel modeller (ilki ana model)
PREFERRED_MODELS = ("llama3.2", "qwen3.5", "llama3")


class AIManager:
    def __init__(
        self,
        local: Any | None = None,
        cloud: Any | None = None,
        enabled: bool | None = None,
        allow_cloud: bool = True,
        timeout: float = 60.0,
    ) -> None:
        self.local = local if local is not None else LocalAI()
        self.cloud = cloud if cloud is not None else CloudAI()
        self.enabled = settings.AI_ENABLED if enabled is None else enabled
        self.allow_cloud = allow_cloud
        self.timeout = timeout
        self.last_provider: str | None = None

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

    # --- yanıt ---------------------------------------------------------------
    def answer(self, prompt: str) -> str:
        """Önce yerel, sonra bulut. Hiçbiri yoksa anlamlı mesaj."""
        if not self.enabled:
            return "Yapay zekâ şu anda kapalı, temel komutlardan birini dene (yardım)."

        # 1) yerel (birden çok model varsa sırayla)
        try:
            if self.local.available():
                for model in self._candidate_models()[:3]:
                    self.local.model = model
                    reply = self.local.ask(prompt, system=SYSTEM_PROMPT, timeout=self.timeout)
                    if reply:
                        self.last_provider = "local"
                        return reply
        except Exception:
            pass

        # 2) bulut (izin gerektirir)
        try:
            if (
                self.allow_cloud
                and self.cloud.available()
                and permissions.needs_confirmation("ai", "cloud")
            ):
                reply = self.cloud.ask(prompt, system=SYSTEM_PROMPT)
                if reply:
                    self.last_provider = "cloud"
                    return reply
        except Exception:
            pass

        self.last_provider = None
        return "Yapay zekâ şu anda kullanılamıyor (yerel model ve bulut erişilemiyor)."
