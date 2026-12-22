"""LUKA — oturum yaşam döngüsü.

Oturum başlat/kapat, aktif bağlamı ve geçici durumu tutar.
Kalıcı veri hafıza modülünün işidir; burası yalnızca oturum içi durumdur.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from config import settings


class Session:
    def __init__(self, session_id: str, idle_timeout: int | None = None) -> None:
        self.id = session_id
        self.started_at = datetime.now()
        self.last_activity = self.started_at
        self.idle_timeout = idle_timeout
        self.active = True
        self.context: dict[str, Any] = {}

    def touch(self) -> None:
        """Her komutta çağrılır: hareketsizlik süresini sıfırlar."""
        self.last_activity = datetime.now()

    def close(self) -> None:
        self.active = False

    @property
    def duration_seconds(self) -> float:
        return (datetime.now() - self.started_at).total_seconds()

    @property
    def idle_seconds(self) -> float:
        return (datetime.now() - self.last_activity).total_seconds()

    def is_idle_expired(self) -> bool:
        """Hareketsizlik sınırı aşıldı mı? (0 = kapalı)"""
        if not self.idle_timeout:
            return False
        return self.idle_seconds > self.idle_timeout


class SessionManager:
    def __init__(self, idle_timeout: int | None = None) -> None:
        self._session: Session | None = None
        self._counter = 0
        self.idle_timeout = idle_timeout if idle_timeout is not None else settings.IDLE_TIMEOUT_SECONDS

    # --- hareketsizlik -------------------------------------------------------
    def check_idle(self) -> bool:
        """Süre aşıldıysa oturumu kapatır ve True döner."""
        session = self._session
        if session is None or not session.active:
            return False
        if session.is_idle_expired():
            session.close()
            return True
        return False

    def start(self) -> Session:
        self._counter += 1
        self._session = Session(f"session-{self._counter:04d}", idle_timeout=self.idle_timeout)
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
