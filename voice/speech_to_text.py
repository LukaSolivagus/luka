"""LUKA — konuşmadan metne (STT).

Mikrofon yoksa ya da gerekli paket kurulu değilse `available()` False döner.
Gerçek STT için `SpeechRecognition` + `faster-whisper` (Faz 5 kurulumu).
"""
from __future__ import annotations


def available() -> bool:
    try:
        import speech_recognition  # noqa: F401

        return True
    except Exception:
        return False


def listen(timeout: float = 5.0, phrase_limit: float = 10.0) -> str | None:
    """Mikrofonu dinle ve metne çevir. Başarısızsa None."""
    if not available():
        return None
    try:
        import speech_recognition as sr

        rec = sr.Recognizer()
        with sr.Microphone() as source:
            rec.adjust_for_ambient_noise(source, duration=0.5)
            audio = rec.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
        return rec.recognize_google(audio, language="tr-TR")
    except Exception:
        return None
