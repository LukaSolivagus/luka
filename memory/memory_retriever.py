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
        """Soru doğrudan bir hafıza kaydıyla yanıtlanabiliyorsa cevabı döndür.

        Sadece GERÇEKTEN ilgiliyse: soru kelimelerinin çoğu kayıtta geçmeli.
        ("Türkiye'nin başkenti neresi?" gibi sorular hafızaya bağlanmamalı.)
        """
        from memory.memory_search import _stem

        q_words = {_stem(w) for w in (query or "").split() if len(w) > 3}
        if not q_words:
            return None
        for hit in self.retrieve(query, limit=3):
            if hit.kind != "memory" or hit.score < 0.45:
                continue
            content_words = {_stem(w) for w in hit.content.split() if len(w) > 3}
            overlap = len(q_words & content_words) / len(q_words)

            # Soruda geçen isim (büyük harfle başlayan kelime) kayıtta yoksa
            # bu kayıt cevap olamaz: "Ayşe" sorulunca "Mehmet" kaydı dönmesin.
            q_names = {_stem(w) for w in (query or "").split()
                       if w[:1].isupper() and len(w) > 2}
            content_names = {_stem(w) for w in hit.content.split()
                             if w[:1].isupper() and len(w) > 2}
            if q_names and not (q_names & content_names):
                continue
            if overlap >= 0.5:
                return f"{hit.content} efendim."
        return None
