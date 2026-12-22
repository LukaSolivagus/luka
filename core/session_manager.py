"""LUKA — oturum yaşam döngüsü.

Oturum başlat/kapat, aktif bağlamı ve geçici durumu tutar.
Kalıcı veri hafıza modülünün işidir; burası yalnızca oturum içi durumdur.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any


class Session:
    def __init__(self, session_id: str) -> None:
        self.id = session_id
        self.started_at = datetime.now()
        self.active = True
        self.context: dict[str, Any] = {}

    def close(self) -> None:
        self.active = False

    @property
    def duration_seconds(self) -> float:
        return (datetime.now() - self.started_at).total_seconds()


class SessionManager:
    def __init__(self) -> None:
        self._session: Session | None = None
        self._counter = 0

    def start(self) -> Session:
        self._counter += 1
        self._session = Session(f"session-{self._counter:04d}")
        return self._session

    def close(self) -> None:
        if self._session is not None:
            self._session.close()

    @property
    def current(self) -> Session | None:
        return self._session

    @property
    def is_active(self) -> bool:
        return self._session is not None and self._session.active

    def set_context(self, key: str, value: Any) -> None:
        if self._session is not None:
            self._session.context[key] = value

    def get_context(self, key: str, default: Any = None) -> Any:
        if self._session is None:
            return default
        return self._session.context.get(key, default)
