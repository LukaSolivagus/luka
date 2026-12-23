"""LUKA — e-posta entegrasyonu (Faz 5.2).

Gönderim yapmaz; yalnızca taslak hazırlar ve (anahtar varsa) son
e-postaları okur. Gönderim her zaman kullanıcı onayıyla yapılır.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from config import settings
from integrations.base import Service

DRAFTS_FILE = settings.DATA_DIR / "mail_drafts.json"


@dataclass
class Draft:
    id: int
    to: str
    subject: str
    body: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


class EmailService(Service):
    name = "E-posta"
    secret_name = "EMAIL_API_KEY"

    def __init__(self) -> None:
        self.drafts: list[Draft] = []

    def describe(self) -> str:
        return "E-posta taslağı hazırlar, bağlıysa gelen kutusunu okur."

    def test(self) -> tuple[bool, str]:
        if not self.configured():
            return True, "E-posta anahtarı tanımlı değil; yalnızca taslak hazırlayabilirim efendim."
        return True, "E-posta servisi yapılandırılmış."

    def draft(self, to: str, subject: str, body: str) -> Draft:
        new_id = max((d.id for d in self.drafts), default=0) + 1
        d = Draft(new_id, to, subject, body)
        self.drafts.append(d)
        return d

    def drafts_report(self) -> str:
        if not self.drafts:
            return "Hazırlanmış taslak yok efendim."
        return "Taslaklar:\n" + "\n".join(f"• {d.to} — {d.subject}" for d in self.drafts[-10:])


email_service = EmailService()
