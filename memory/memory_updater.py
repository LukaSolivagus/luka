"""LUKA — hafıza güncelleyici (Faz 4.4 / 4.6).

Var olan bir bilgiye yeni bilgi eklendiğinde çelişki var mı bakar,
düzeltme/silme işlemlerini yönetir.
"""
from __future__ import annotations

from dataclasses import dataclass

from memory.database import Database


@dataclass
class UpdateResult:
    status: str          # "added" | "updated" | "conflict" | "duplicate"
    memory_id: int | None
    message: str


def _similar(a: str, b: str) -> bool:
    """İki cümle aynı konuyu mu anlatıyor? (kaba örtüşme)"""
    wa = set(w.strip(".,!?:;").lower() for w in a.split() if len(w) > 3)
    wb = set(w.strip(".,!?:;").lower() for w in b.split() if len(w) > 3)
    if not wa or not wb:
        return False
    return len(wa & wb) / len(wa | wb) >= 0.5


class MemoryUpdater:
    def __init__(self, db: Database) -> None:
        self.db = db

    def add_or_update(self, content: str, kind: str = "info", subject: str = "",
                      source: str = "user", confidence: float = 1.0) -> UpdateResult:
        """Bilgi zaten varsa güncelle, çelişki varsa bildir, yoksa ekle."""
        existing = self.db.find_memories(content, limit=10)
        for row in existing:
            if _similar(row["content"], content):
                if row["content"].strip().lower() == content.strip().lower():
                    return UpdateResult("duplicate", row["id"], "Bu bilgi zaten hafızamda efendim.")
                # aynı konu, farklı içerik → güncelle ve bildir
                self.db.update_memory(row["id"], content=content, kind=kind or row["kind"],
                                      subject=subject or row["subject"])
                return UpdateResult(
                    "updated", row["id"],
                    f"Eski bilgiyi güncelledim efendim: '{row['content']}' → '{content}'",
                )
        if subject:
            for row in self.db.find_memories_by_subject(subject, limit=5):
                if _similar(row["content"], content):
                    self.db.update_memory(row["id"], content=content)
                    return UpdateResult("updated", row["id"], f"Bilgiyi güncelledim efendim: {content}")
        new_id = self.db.add_memory(content, kind=kind, subject=subject,
                                    source=source, confidence=confidence)
        return UpdateResult("added", new_id, f"Kaydettim efendim: {content}")

    def correct(self, memory_id: int, new_content: str) -> bool:
        return self.db.update_memory(memory_id, content=new_content)

    def delete(self, memory_id: int) -> bool:
        return self.db.delete_memory(memory_id)

    def conflicts(self, content: str) -> list[str]:
        """Aynı konuda farklı içerikli kayıtlar var mı?"""
        out = []
        for row in self.db.find_memories(content, limit=10):
            if _similar(row["content"], content) and row["content"].strip().lower() != content.strip().lower():
                out.append(row["content"])
        return out
