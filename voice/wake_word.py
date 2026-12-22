"""LUKA — uyandırma kelimesi.

"luka" duyulduğunda tetiklenir. Metin tabanlı bir ön kontrol sağlar;
sürekli mikrofon dinleme Faz 5'in son adımında (openwakeword) eklenir.
"""
from __future__ import annotations

from config import settings


def contains_wake_word(text: str, wake_word: str | None = None) -> bool:
    word = (wake_word or settings.WAKE_WORD).lower()
    return word in (text or "").lower()


def strip_wake_word(text: str, wake_word: str | None = None) -> str:
    """'Luka, saat kaç' → 'saat kaç'."""
    word = (wake_word or settings.WAKE_WORD)
    lowered = text.strip()
    for i in range(len(lowered)):
        if lowered[i:].lower().startswith(word.lower()):
            rest = lowered[i + len(word):]
            return rest.lstrip(" ,.:;!?").strip()
    return lowered


def available() -> bool:
    try:
        import openwakeword  # noqa: F401

        return True
    except Exception:
        return False
