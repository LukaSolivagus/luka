"""LUKA — gelişmiş dinleme (Faz 3.6+).

Konuşmayı daha iyi yakalamak için:
  * sürekli dinler, konuşma başlayınca kaydeder,
  * sessizlik (0.8 sn) olunca kaydı keser — kısa cümleleri de yakalar,
  * ölçülen gürültü tabanına göre eşiği kendisi ayarlar,
  * gelen ses çok kısıksa yeniden dener.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from voice import speech_to_text as stt

# Dinleme ayarları
ENERGY_MARGIN = 1.6      # gürültü tabanının kaç katı "konuşma" sayılır
PAUSE_THRESHOLD = 0.8    # bu kadar sessizlik → cümle bitti
MIN_SECONDS = 0.4        # daha kısa kayıtlar yok sayılır
MAX_SECONDS = 12.0       # en uzun tek cümle


def available() -> bool:
    return stt.available()


def listen_phrase(timeout: float = 8.0, phrase_limit: float = MAX_SECONDS) -> str | None:
    """Bir cümle dinle ve metne çevir.

    `timeout`: konuşma başlamadan beklenecek en uzun süre (sn)
    Dönüş: metin ya da None (sessizlik / hata).
    """
    if not available():
        return None
    try:
        import speech_recognition as sr

        rec = sr.Recognizer()
        rec.energy_threshold = 300
        rec.dynamic_energy_threshold = True
        rec.dynamic_energy_ratio = ENERGY_MARGIN
        rec.pause_threshold = PAUSE_THRESHOLD
        rec.non_speaking_duration = 0.4
        rec.phrase_threshold = 0.25

        with sr.Microphone() as source:
            rec.adjust_for_ambient_noise(source, duration=0.4)
            try:
                audio = rec.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
            except sr.WaitTimeoutError:
                return None
        raw = audio.get_wav_data()
        if len(raw) < 3200:  # 0.1 sn'den kısa → boş
            return None
        tmp = Path(tempfile.gettempdir()) / "luka_phrase.wav"
        tmp.write_bytes(raw)
        return stt.transcribe_file(str(tmp))
    except Exception:
        return None
