"""LUKA — Google Calendar (Faz 5.2).

Etkinlik listeleme, oluşturma, silme ve yaklaşan etkinlik raporu.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass
class CalResult:
    ok: bool
    message: str
    data: object | None = None


def _service():
    from integrations import google_auth

    return google_auth.service("calendar", "v3")


def list_events(days: int = 7, limit: int = 20) -> CalResult:
    """Önümüzdeki N günün etkinlikleri."""
    try:
        svc = _service()
        now = datetime.now(timezone.utc).isoformat()
        end = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        resp = svc.events().list(
            calendarId="primary", timeMin=now, timeMax=end,
            maxResults=limit, singleEvents=True, orderBy="startTime",
        ).execute()
        items = resp.get("items", [])
        if not items:
            return CalResult(True, f"Önümüzdeki {days} günde etkinlik yok efendim.", [])
        lines = []
        for e in items:
            start = e.get("start", {}).get("dateTime") or e.get("start", {}).get("date", "")
            lines.append(f"• {start[:16]} — {e.get('summary', '(başlıksız)')}")
        return CalResult(True, f"Önümüzdeki {days} günün etkinlikleri:\n" + "\n".join(lines), items)
    except Exception as exc:
        return CalResult(False, f"Takvime ulaşamadım efendim: {exc}")


def today() -> CalResult:
    return list_events(days=1)


def add_event(title: str, start_iso: str, end_iso: str | None = None,
              description: str = "") -> CalResult:
    """Etkinlik oluştur. start_iso: '2026-12-25T14:00:00' (yerel saat)."""
    try:
        svc = _service()
        if not end_iso:
            start_dt = datetime.fromisoformat(start_iso)
            end_iso = (start_dt + timedelta(hours=1)).isoformat()
        body = {
            "summary": title,
            "description": description,
            "start": {"dateTime": start_iso, "timeZone": "Europe/Istanbul"},
            "end": {"dateTime": end_iso, "timeZone": "Europe/Istanbul"},
        }
        created = svc.events().insert(calendarId="primary", body=body).execute()
        return CalResult(True, f"Etkinlik eklendi efendim: {created.get('summary')} "
                                f"({created.get('start', {}).get('dateTime', '')[:16]})", created)
    except Exception as exc:
        return CalResult(False, f"Etkinlik eklenemedi efendim: {exc}")


def delete_event(event_id: str) -> CalResult:
    try:
        svc = _service()
        svc.events().delete(calendarId="primary", eventId=event_id).execute()
        return CalResult(True, "Etkinlik silindi efendim.")
    except Exception as exc:
        return CalResult(False, f"Etkinlik silinemedi efendim: {exc}")
