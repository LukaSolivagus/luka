"""LUKA — olay veri yolu.

Modüller birbirini doğrudan çağırmaz; olay yayınlayıp dinler.
Örnek olaylar: "command.received", "command.executed", "error".
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

Handler = Callable[[dict[str, Any]], None]


class EventManager:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)
        self._history: list[tuple[str, dict[str, Any]]] = []

    def subscribe(self, event: str, handler: Handler) -> None:
        self._subscribers[event].append(handler)

    def unsubscribe(self, event: str, handler: Handler) -> None:
        if handler in self._subscribers.get(event, []):
            self._subscribers[event].remove(handler)

    def publish(self, event: str, payload: dict[str, Any] | None = None) -> None:
        data = payload or {}
        self._history.append((event, data))
        for handler in list(self._subscribers.get(event, [])):
            try:
                handler(data)
            except Exception:
                # Bir abone patlarsa diğerleri ve akış etkilenmesin.
                continue

    def history(self) -> list[tuple[str, dict[str, Any]]]:
        return list(self._history)

    def clear(self) -> None:
        self._history.clear()
        self._subscribers.clear()
