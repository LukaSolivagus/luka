"""LUKA — hafızada arama.

Anahtar kelimeye göre anı ve mesaj arar, ilgililik sırasına koyar.
Kayıt yazmaz; onu memory_manager yapar.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from memory.database import Database


@dataclass
class Hit:
    kind: str      # "memory" | "message"
    content: str
    score: float
    created_at: str


class MemorySearch:
    def __init__(self, db: Database) -> None:
        self.db = db

    def search(self, term: str, limit: int = 5) -> list[Hit]:
        term = term.strip().lower()
        if not term:
            return []
        words = [w for w in term.split() if w]

        hits: list[Hit] = []

        for row in self.db.find_memories(term, limit=limit * 2):
            hits.append(Hit("memory", row["content"], self._score(row["content"], words), row["created_at"]))

        for row in self.db.recent_messages(limit=200):
            if term in (row["content"] or "").lower():
                hits.append(Hit("message", row["content"], self._score(row["content"], words) * 0.8, row["created_at"]))

        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]

    @staticmethod
    def _score(content: str, words: list[str]) -> float:
        text = (content or "").lower()
        if not words:
            return 0.0
        matched = sum(1 for w in words if w in text)
        return matched / len(words)
