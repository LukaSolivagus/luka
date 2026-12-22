"""LUKA — komut yorumlama ve yönlendirme.

Metni niyete çevirir, doğru modüle yönlendirir.
İşlemi fiilen yapmaz; onu araçlar ve yapay zekâ yapar.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Command:
    raw: str
    intent: str
    args: dict[str, str] = field(default_factory=dict)
    source: str = "text"


# Niyet sözlüğü: (niyet, anahtar kelimeler)
_INTENTS: list[tuple[str, tuple[str, ...]]] = [
    ("greeting", ("merhaba", "selam", "günaydın", "iyi akşamlar", "hello")),
    ("time", ("saat kaç", "saati söyle", "şu an saat")),
    ("system_info", ("sistem durumu", "sistem bilgisi", "ram", "cpu", "disk", "pil")),
    ("open_app", ("aç", "başlat", "çalıştır")),
    ("close_app", ("kapat", "durdur")),
    ("web_search", ("ara", "google", "internette")),
    ("memory_search", ("hatırla", "hatırlıyor musun", "hafızada")),
    ("help", ("yardım", "ne yapabilirsin", "komutlar")),
    ("exit", ("çık", "kapat kendini", "görüşürüz", "hoşça kal")),
]


def detect_intent(text: str) -> Command:
    lowered = text.strip().lower()
    for intent, keywords in _INTENTS:
        for kw in keywords:
            if kw in lowered:
                return Command(raw=text, intent=intent, args=_extract_args(intent, lowered))
    return Command(raw=text, intent="unknown")


def _extract_args(intent: str, lowered: str) -> dict[str, str]:
    if intent in {"open_app", "close_app"}:
        for prefix in ("aç ", "başlat ", "çalıştır ", "kapat ", "durdur "):
            if lowered.startswith(prefix):
                return {"target": lowered[len(prefix):].strip()}
        for sep in (" aç", " kapat"):
            if sep in lowered:
                return {"target": lowered.replace(sep, "").strip()}
    if intent == "web_search":
        for prefix in ("ara:", "ara ", "internette ara "):
            if lowered.startswith(prefix):
                return {"query": lowered[len(prefix):].strip()}
    return {}


class CommandHandler:
    def handle(self, text: str, source: str = "text") -> Command:
        command = detect_intent(text)
        command.source = source
        return command
