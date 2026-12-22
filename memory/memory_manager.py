"""LUKA — hafıza yöneticisi.

Hafıza API'si: kaydet, hatırla, unut. SQL detayları database.py'de.
"""
from __future__ import annotations

from typing import Any

from memory.database import Database
from memory.memory_search import Hit, MemorySearch


class MemoryManager:
    def __init__(self, db: Database | None = None) -> None:
        self.db = db or Database()
        self.search_engine = MemorySearch(self.db)

    # --- konuşma kaydı -------------------------------------------------------
    def log_exchange(self, user_text: str, reply: str, intent: str | None = None) -> None:
        self.db.add_message("user", user_text, intent)
        self.db.add_message("assistant", reply, intent)

    def recent(self, limit: int = 10) -> list[dict[str, Any]]:
        return [dict(r) for r in self.db.recent_messages(limit)]

    # --- anılar --------------------------------------------------------------
    def remember(self, content: str, key: str | None = None, tags: str = "") -> int:
        return self.db.add_memory(content, key=key, tags=tags)

    def recall(self, term: str, limit: int = 5) -> list[Hit]:
        return self.search_engine.search(term, limit=limit)

    def forget_all(self) -> int:
        return self.db.delete_memories()

    # --- tercihler -----------------------------------------------------------
    def set_preference(self, key: str, value: str) -> None:
        self.db.set_preference(key, value)

    def get_preference(self, key: str, default: str | None = None) -> str | None:
        return self.db.get_preference(key, default)

    def close(self) -> None:
        self.db.close()
