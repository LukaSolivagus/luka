"""LUKA — hafızada arama (Faz 4.5).

İki yöntem:
  1) Klasik arama: kelime/isim/tarih/kategori eşleşmesi (SQL LIKE + puanlama)
  2) Anlamsal arama: kelimeler birebir aynı olmasa da anlamca yakın bilgileri
     bulur. Yerel bir TF-IDF/vektör benzerliği kullanır — internet gerekmez,
     ek model indirmez.

`search()` ikisini birleştirir ve ilgililik sırasına koyar.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from memory.database import Database

_WORD_RE = re.compile(r"\w+", re.UNICODE)

# Türkçe ekleri kabaca kırpmak için yaygın son ekler
_SUFFIXES = ("lar", "ler", "ın", "in", "un", "ün", "ı", "i", "u", "ü",
             "da", "de", "ta", "te", "dan", "den", "tan", "ten",
             "nın", "nin", "nun", "nün", "sı", "si", "su", "sü", "ya", "ye")

# Anlamca ilgili kelime grupları (eş anlamlı / ilişkili)
_SYNONYMS: dict[str, set[str]] = {
    "doğum": {"yaş", "gün", "birthday", "doğdu", "doğum günü"},
    "gün": {"tarih", "doğum günü", "zaman"},
    "tarih": {"gün", "zaman", "tarihinde", "ay"},
    "toplantı": {"randevu", "görüşme", "buluşma", "meeting"},
    "randevu": {"toplantı", "görüşme", "buluşma"},
    "telefon": {"numara", "cep", "gsm", "tel"},
    "numara": {"telefon", "cep", "gsm"},
    "adres": {"ev", "konum", "yer"},
    "tercih": {"sev", "beğen", "istek", "hoşlan"},
    "proje": {"çalışma", "iş", "geliştirme", "plan"},
    "not": {"bilgi", "kayıt", "hatırla"},
    "şifre": {"parola", "kod"},
    "para": {"maaş", "ücret", "ödeme", "hesap"},
    "tatil": {"izin", "gezi", "seyahat"},
}


@dataclass
class Hit:
    kind: str      # "memory" | "message"
    content: str
    score: float
    created_at: str
    id: int | None = None
    memory_kind: str = ""
    subject: str = ""


def _stem(word: str) -> str:
    """Türkçe kelimenin kaba kökü: 'ahmet'in' → 'ahmet', 'doğum' → 'doğum'."""
    w = word.lower().strip("'’\".,!?:;()[]")
    if len(w) <= 4:
        return w
    for suf in sorted(_SUFFIXES, key=len, reverse=True):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def _tokens(text: str) -> list[str]:
    return [_stem(w) for w in _WORD_RE.findall((text or "").lower())]


def _expand(tokens: list[str]) -> set[str]:
    out: set[str] = set(tokens)
    for t in tokens:
        for key, syns in _SYNONYMS.items():
            if t == key or t.startswith(key[:4]):
                out |= {_stem(s) for s in syns}
    return out


class MemorySearch:
    def __init__(self, db: Database) -> None:
        self.db = db

    # --- klasik --------------------------------------------------------------
    def search(self, term: str, limit: int = 5) -> list[Hit]:
        term = (term or "").strip().lower()
        if not term:
            return []
        words = [w for w in _WORD_RE.findall(term) if w]
        hits: list[Hit] = []

        rows = self.db.find_memories(term, limit=limit * 3)
        seen: set[int] = set()
        for row in rows:
            seen.add(row["id"])
            hits.append(self._hit_from_row(row, self._score(row["content"], words)))

        # kelime köküne göre de ara: "süt" → "süt almam lazım"
        for row in self.db.all_memories(limit=500):
            if row["id"] in seen:
                continue
            content = (row["content"] or "").lower()
            if any(w and w in content for w in words):
                hits.append(self._hit_from_row(row, self._score(content, words)))

        # konuşma kayıtları: hafızada yoksa yine de bulunsun (düşük puanla)
        if not hits:
            for row in self.db.recent_messages(limit=200):
                if term in (row["content"] or "").lower():
                    hits.append(Hit("message", row["content"],
                                    self._score(row["content"], words) * 0.8, row["created_at"]))

        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]

    # --- anlamsal ------------------------------------------------------------
    def semantic_search(self, term: str, limit: int = 5) -> list[Hit]:
        """Anlam benzerliğine göre arama (TF-IDF kosinüs benzerliği)."""
        query_tokens = _tokens(term)
        if not query_tokens:
            return []
        rows = self.db.all_memories(limit=500)
        if not rows:
            return []

        docs = [_tokens(r["content"]) for r in rows]
        n = len(docs)
        df: dict[str, int] = {}
        for doc in docs:
            for tok in set(doc):
                df[tok] = df.get(tok, 0) + 1

        def idf(tok: str) -> float:
            return math.log((n + 1) / (df.get(tok, 0) + 1)) + 1.0

        def vector(tokens: list[str]) -> dict[str, float]:
            vec: dict[str, float] = {}
            for tok in tokens:
                vec[tok] = vec.get(tok, 0.0) + 1.0
            return {k: v * idf(k) for k, v in vec.items()}

        q_vec = vector(_expand(query_tokens))
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scored: list[tuple[float, Any]] = []
        for row, doc in zip(rows, docs):
            d_vec = vector(_expand(doc))
            d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
            dot = sum(q_vec[k] * d_vec.get(k, 0.0) for k in q_vec)
            sim = dot / (q_norm * d_norm)
            if sim > 0.05:
                scored.append((sim, row))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [self._hit_from_row(row, round(sim, 3)) for sim, row in scored[:limit]]

    # --- birleşik ------------------------------------------------------------
    def recall(self, term: str, limit: int = 5) -> list[Hit]:
        """Klasik + anlamsal sonuçları birleştir, en iyileri döndür."""
        combined: dict[str, Hit] = {}
        for hit in self.search(term, limit=limit) + self.semantic_search(term, limit=limit):
            key = hit.content
            if key not in combined or hit.score > combined[key].score:
                combined[key] = hit
        results = sorted(combined.values(), key=lambda h: h.score, reverse=True)
        return results[:limit]

    # --- yardımcı ------------------------------------------------------------
    @staticmethod
    def _score(content: str, words: list[str]) -> float:
        text = (content or "").lower()
        if not words:
            return 0.0
        matched = sum(1 for w in words if w in text)
        return matched / len(words)

    @staticmethod
    def _hit_from_row(row: Any, score: float) -> Hit:
        keys = row.keys() if hasattr(row, "keys") else []
        return Hit(
            kind="memory",
            content=row["content"],
            score=round(score, 3),
            created_at=row["created_at"] if "created_at" in keys else "",
            id=row["id"] if "id" in keys else None,
            memory_kind=row["kind"] if "kind" in keys else "",
            subject=row["subject"] if "subject" in keys else "",
        )
