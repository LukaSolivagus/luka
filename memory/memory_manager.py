"""LUKA — hafıza yöneticisi (Faz 4).

Hafıza API'si: kaydet, hatırla, güncelle, sil, kategoriye göre listele.
SQL detayları database.py'de; arama memory_search'te; bilgi çıkarma
memory_extractor'da; doğrulama memory_validator'da.
"""
from __future__ import annotations

from typing import Any

from memory import memory_extractor, memory_validator
from memory.database import Database
from memory.memory_retriever import MemoryRetriever
from memory.memory_search import Hit, MemorySearch
from memory.memory_types import LABELS, MemoryKind
from memory.memory_updater import MemoryUpdater, UpdateResult


class MemoryManager:
    def __init__(self, db: Database | None = None) -> None:
        self.db = db or Database()
        self.search_engine = MemorySearch(self.db)
        self.retriever = MemoryRetriever(self.search_engine)
        self.updater = MemoryUpdater(self.db)
        self.paused = False          # "hafızayı durdur" → otomatik kayıt kapalı
        self.pending: dict[str, str] | None = None   # onay bekleyen bilgi
        self.pending_correction: bool = False        # düzeltme bekliyor

    # --- konuşma kaydı -------------------------------------------------------
    def log_exchange(self, user_text: str, reply: str, intent: str | None = None) -> None:
        self.db.add_message("user", user_text, intent)
        self.db.add_message("assistant", reply, intent)

    def recent(self, limit: int = 10) -> list[dict[str, Any]]:
        return [dict(r) for r in self.db.recent_messages(limit)]

    # --- anılar --------------------------------------------------------------
    def remember(self, content: str, key: str | None = None, tags: str = "",
                 kind: str = MemoryKind.INFO.value, subject: str = "",
                 source: str = "user") -> int:
        return self.db.add_memory(content, key=key, tags=tags, kind=kind,
                                  subject=subject, source=source)

    def recall(self, term: str, limit: int = 5) -> list[Hit]:
        return self.search_engine.recall(term, limit=limit)

    def search(self, term: str, limit: int = 5) -> list[Hit]:
        return self.search_engine.search(term, limit=limit)

    def semantic_search(self, term: str, limit: int = 5) -> list[Hit]:
        return self.search_engine.semantic_search(term, limit=limit)

    def all(self, limit: int = 50) -> list[dict[str, Any]]:
        return [dict(r) for r in self.db.all_memories(limit)]

    def by_kind(self, kind: str, limit: int = 20) -> list[dict[str, Any]]:
        return [dict(r) for r in self.db.memories_by_kind(kind, limit)]

    def update(self, memory_id: int, content: str) -> bool:
        return self.db.update_memory(memory_id, content=content)

    def delete(self, memory_id: int) -> bool:
        return self.db.delete_memory(memory_id)

    def forget_all(self) -> int:
        return self.db.delete_memories()

    # --- otomatik çıkarma ----------------------------------------------------
    def consider(self, text: str) -> memory_extractor.Extracted | None:
        """Cümlede hatırlanabilir bilgi var mı? (kaydetmez, onay için döndürür)"""
        if self.paused:
            return None
        extracted = memory_extractor.extract(text)
        if extracted is None:
            return None
        ok, _reason = memory_validator.is_valid(extracted.content)
        if not ok:
            return None
        extracted.confidence = memory_validator.confidence_for(extracted.content)
        return extracted

    def confirm_pending(self) -> UpdateResult | None:
        """Onay bekleyen bilgiyi kaydet."""
        if not self.pending:
            return None
        data = self.pending
        self.pending = None
        return self.updater.add_or_update(
            data["content"], kind=data.get("kind", "info"),
            subject=data.get("subject", ""), source="chat",
            confidence=float(data.get("confidence", 0.8)),
        )

    def reject_pending(self) -> None:
        self.pending = None

    # --- tercihler -----------------------------------------------------------
    def set_preference(self, key: str, value: str) -> None:
        self.db.set_preference(key, value)

    def get_preference(self, key: str, default: str | None = None) -> str | None:
        return self.db.get_preference(key, default)

    def close(self) -> None:
        self.db.close()

    # --- yardımcı ------------------------------------------------------------
    @staticmethod
    def kind_label(kind: str) -> str:
        return LABELS.get(kind, kind)
