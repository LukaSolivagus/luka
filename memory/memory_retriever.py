"""LUKA — ilgili bilgiyi geri getirme (Faz 4.5 / 4.7).

Soruya en yakın hafıza kayıtlarını bulur ve yapay zekâya bağlam olarak verir.
"""
from __future__ import annotations

from memory.memory_search import Hit, MemorySearch
from memory.memory_types import LABELS


class MemoryRetriever:
    def __init__(self, search: MemorySearch) -> None:
        self.search = search

    def retrieve(self, query: str, limit: int = 3) -> list[Hit]:
        """Soruya en uygun kayıtlar (klasik + anlamsal birleşik)."""
        return self.search.recall(query, limit=limit)

    def context_text(self, query: str, limit: int = 3) -> str:
        """Yapay zekâya verilecek bağlam metni."""
        hits = self.retrieve(query, limit=limit)
        if not hits:
            return ""
        lines = []
        for h in hits:
            label = LABELS.get(h.memory_kind, h.memory_kind or "bilgi")
            lines.append(f"- ({label}) {h.content}")
        return "Hafızamdaki ilgili bilgiler:\n" + "\n".join(lines)

    def answer_direct(self, query: str) -> str | None:
        """Soru doğrudan bir hafıza kaydıyla yanıtlanabiliyorsa cevabı döndür."""
        hits = self.retrieve(query, limit=3)
        if not hits:
            return None
        top = hits[0]
        if top.score >= 0.45:
            return f"{top.content} efendim."
        return None
