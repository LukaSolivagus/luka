"""LUKA — hafıza türleri ve kategorileri (Faz 4.1 / 4.3)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class MemoryKind(str, Enum):
    PERSONAL = "personal"   # kişisel: tercihler, tanıdıklar, önemli tarihler
    PROJECT = "project"     # proje: kararlar, dosyalar, ilerleme
    EVENT = "event"         # olay/zaman: doğum günü, toplantı, randevu
    INFO = "info"           # bilgi: notlar, araştırmalar, öğrenilenler
    SHORT = "short"         # kısa süreli: devam eden konuşma bağlamı

    @classmethod
    def from_text(cls, value: str | None) -> "MemoryKind":
        if not value:
            return cls.INFO
        try:
            return cls(value.lower())
        except Exception:
            return cls.INFO


# Türkçe etiketler (kullanıcıya gösterim için)
LABELS: dict[str, str] = {
    MemoryKind.PERSONAL.value: "kişisel",
    MemoryKind.PROJECT.value: "proje",
    MemoryKind.EVENT.value: "olay",
    MemoryKind.INFO.value: "bilgi",
    MemoryKind.SHORT.value: "kısa süreli",
}


@dataclass
class Memory:
    id: int | None = None
    content: str = ""
    kind: str = MemoryKind.INFO.value
    subject: str = ""          # ilgili kişi/konu (ör. "ahmet")
    tags: str = ""
    source: str = "user"       # "user" | "chat" | "manual"
    confidence: float = 1.0
    created_at: str = ""
    updated_at: str = ""
    meta: dict[str, str] = field(default_factory=dict)

    @property
    def label(self) -> str:
        return LABELS.get(self.kind, self.kind)
