"""LUKA — sesli oturum akışı (Faz 3.7).

Akış:
  * "LUKA" uyandırma kelimesi duyulunca (ya da --voice-session ile doğrudan) uyanır,
  * mikrofonu dinler, söyleneni metne çevirir,
  * yanıtı yapay zekâdan/komut sisteminden alır,
  * sesli okur (TTS),
  * oturumu açık tutar; hareketsizlikte beklemeye geçer,
  * kullanıcı "kapat/uyu/oturumu bitir" derse oturumu kapatır.

Mikrofon yoksa ya da ses paketleri eksikse sessizce durur; klavye kullanımı etkilenmez.
"""
from __future__ import annotations

import threading
import time
from typing import Callable

from config import settings
from voice import listening, normalizer, speech_to_text, text_to_speech, wake_word


class VoiceSession:
    """Sesli dinleme döngüsü. Arka planda bir iş parçacığında çalışır."""

    def __init__(
        self,
        assistant,
        on_text: Callable[[str, str], None] | None = None,
        idle_timeout: float | None = None,
        wake_timeout: float = 8.0,
        phrase_limit: float = 8.0,
    ) -> None:
        self.assistant = assistant
        self.on_text = on_text or (lambda user, reply: None)
        self.idle_timeout = idle_timeout if idle_timeout is not None else settings.IDLE_TIMEOUT_SECONDS
        self.wake_timeout = wake_timeout
        self.phrase_limit = phrase_limit
        self.running = False
        self.awake = False
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    # --- durum ---------------------------------------------------------------
    def available(self) -> bool:
        return listening.available()

    # --- yaşam döngüsü -------------------------------------------------------
    def start(self) -> bool:
        if self.running:
            return True
        if not self.available():
            return False
        self._stop.clear()
        self.running = True
        self._thread = threading.Thread(target=self._loop, name="luka-voice", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop.set()
        self.running = False
        self.awake = False

    # --- döngü ---------------------------------------------------------------
    def _loop(self) -> None:
        while not self._stop.is_set():
            text = listening.listen_phrase(timeout=self.wake_timeout, phrase_limit=self.phrase_limit)
            if not text:
                # sessizlik → hareketsizlik süresi dolduysa oturumu kapat
                if self.awake and self.idle_timeout and self.idle_timeout > 0:
                    if getattr(self, "_awake_since", None) and (time.time() - self._awake_since) > self.idle_timeout:
                        self.awake = False
                        self.on_text("", "Bekleme moduna geçtim efendim.")
                continue

            text = normalizer.normalize(text)
            if not text:
                continue

            # 1) uyandırma kelimesi
            if not self.awake:
                if not wake_word.contains_wake_word(text):
                    continue
                self.awake = True
                self._awake_since = time.time()
                rest = wake_word.strip_wake_word(text)
                if not rest:
                    self.on_text(text, "Dinliyorum efendim.")
                    text_to_speech.speak("Dinliyorum efendim.")
                    continue
                text = rest
            else:
                self._awake_since = time.time()

            # 2) kapatma komutu
            lowered = text.lower()
            if any(word in lowered for word in ("uyu", "kapat", "oturumu bitir", "görüşürüz", "sus")):
                self.awake = False
                reply = "Görüşmek üzere efendim."
                self.on_text(text, reply)
                text_to_speech.speak(reply)
                continue

            # 3) yanıt üret
            try:
                reply = self.assistant.handle_input(text)
            except Exception as exc:  # uygulama çökmesin
                reply = "Bir sorun oluştu efendim."
                self.on_text(text, f"Hata: {exc}")
                continue

            self.on_text(text, reply)
            try:
                text_to_speech.speak(reply)
            except Exception:
                pass
