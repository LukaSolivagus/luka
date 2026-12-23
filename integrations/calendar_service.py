"""LUKA — takvim entegrasyonu (Faz 5.2).

Yerel takvim: `data/calendar.json`. Etkinlik ekle, listele, yaklaşanları
getir. Google/Outlook bağlanırsa aynı arayüz kullanılır.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from config import settings
from integrations.base import Service

CALENDAR_FILE = settings.DATA_DIR / "calendar.json"


@dataclass
class Event:
    id: int
    title: str
    when: str                       # ISO: 2026-12-24T14:00
    note: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


class CalendarService(Service):
    name = "Takvim"
    secret_name = "GOOGLE_CALENDAR_KEY"

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else CALENDAR_FILE
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events: list[Event] = []
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            self.events = [Event(**e) for e in json.loads(self.path.read_text(encoding="utf-8"))]
        except Exception:
            self.events = []

    def _save(self) -> None:
        try:
            self.path.write_text(
                json.dumps([asdict(e) for e in self.events], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    # --- yerel takvim her zaman çalışır --------------------------------------
    def available(self) -> bool:
        return True

    def test(self) -> tuple[bool, str]:
        return True, f"Yerel takvim hazır ({len(self.events)} etkinlik)."

    def add(self, title: str, when: str, note: str = "") -> Event:
        new_id = max((e.id for e in self.events), default=0) + 1
        event = Event(new_id, title.strip(), when, note)
        self.events.append(event)
        self._save()
        return event

    def upcoming(self, days: int = 7) -> list[Event]:
        limit = datetime.now() + timedelta(days=days)
        out: list[Event] = []
        for e in self.events:
            try:
                when = datetime.fromisoformat(e.when)
            except Exception:
                continue
            if when <= limit:
                out.append(e)
        out.sort(key=lambda e: e.when)
        return out

    def today(self) -> list[Event]:
        today = datetime.now().date().isoformat()
        return [e for e in self.events if e.when.startswith(today)]

    def remove(self, event_id: int) -> bool:
        before = len(self.events)
        self.events = [e for e in self.events if e.id != event_id]
        self._save()
        return len(self.events) < before

    def report(self, days: int = 7) -> str:
        items = self.upcoming(days)
        if not items:
            return "Yaklaşan etkinlik yok efendim."
        return "Yaklaşan etkinlikler:\n" + "\n".join(
            f"• {e.when.replace('T', ' ')} — {e.title}" for e in items[:10]
        )


calendar_service = CalendarService()
