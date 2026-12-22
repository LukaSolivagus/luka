"""LUKA — konuşmadan metne (STT).

İki motor desteklenir:
  1) faster-whisper (çevrimdışı, yerel model — internet gerekmez)
  2) SpeechRecognition + Google (internet gerekir)

Mikrofon yoksa / paket yoksa `available()` False döner ve None döndürülür;
uygulama çökmez, klavye kullanımı devam eder.
"""
from __future__ import annotations

import tempfile
import wave
from pathlib import Path

import numpy as np

from config import settings

# Whisper modeli (small/tr için iyi, base daha hızlı)
WHISPER_MODEL = getattr(settings, "STT_MODEL", "small")
LANGUAGE = "tr"

_whisper_model = None  # tembel yükleme (ilk kullanımda indirilir)


def _sr_available() -> bool:
    try:
        import speech_recognition  # noqa: F401

        return True
    except Exception:
        return False


def _whisper_available() -> bool:
    try:
        import faster_whisper  # noqa: F401

        return True
    except Exception:
        return False


def available() -> bool:
    """Konuşma tanıma için en az bir motor + mikrofon var mı?"""
    if not (_sr_available() or _whisper_available()):
        return False
    try:
        import speech_recognition as sr

        # mikrofon listesi boşsa donanım yok
        return bool(sr.Microphone.list_microphone_names())
    except Exception:
        return False


def _load_whisper():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        _whisper_model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    return _whisper_model


def _wav_to_float32(path: str) -> np.ndarray | None:
    """WAV dosyasını 16 kHz tek kanal float32 diziye çevir.

    Whisper'a dosya yolu yerine doğrudan dizi veririz: böylece ffmpeg/PyAV
    sürüm uyumsuzluklarından etkilenmez.
    """
    try:
        with wave.open(path, "rb") as w:
            channels = w.getnchannels()
            width = w.getsampwidth()
            rate = w.getframerate()
            frames = w.readframes(w.getnframes())
        if width != 2:
            return None
        data = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        if channels > 1:
            data = data.reshape(-1, channels).mean(axis=1)
        if rate != 16000 and len(data) > 1:
            # basit yeniden örnekleme (16 kHz'e)
            n = int(len(data) * 16000 / rate)
            x_old = np.linspace(0, 1, len(data))
            x_new = np.linspace(0, 1, n)
            data = np.interp(x_new, x_old, data).astype(np.float32)
        return data
    except Exception:
        return None


def _whisper_from_wav(path: str) -> str | None:
    try:
        model = _load_whisper()
        audio = _wav_to_float32(path)
        source = audio if audio is not None and len(audio) else path
        segments, _info = model.transcribe(source, language=LANGUAGE, beam_size=1)
        text = " ".join(seg.text.strip() for seg in segments).strip()
        # sessizlik / gürültüde oluşan tekrar eden sahte çıktıları ayıkla
        if not text or len(set(text.split())) <= 1:
            return None
        return text
    except Exception:
        return None


def record(seconds: float = 5.0, device_index: int | None = None) -> str | None:
    """Mikrofondan kayıt al ve geçici WAV dosyası döndür."""
    try:
        import speech_recognition as sr

        rec = sr.Recognizer()
        mic = sr.Microphone(device_index=device_index)
        with mic as source:
            rec.adjust_for_ambient_noise(source, duration=0.4)
            audio = rec.listen(source, timeout=seconds, phrase_time_limit=seconds)
        tmp = Path(tempfile.gettempdir()) / "luka_stt.wav"
        with open(tmp, "wb") as fh:
            fh.write(audio.get_wav_data())
        return str(tmp)
    except Exception:
        return None


def transcribe_file(path: str) -> str | None:
    """WAV dosyasını metne çevir (önce whisper, sonra Google)."""
    if not path or not Path(path).exists():
        return None
    if _whisper_available():
        text = _whisper_from_wav(path)
        if text:
            return text
    if _sr_available():
        try:
            import speech_recognition as sr

            rec = sr.Recognizer()
            with sr.AudioFile(path) as source:
                audio = rec.record(source)
            return rec.recognize_google(audio, language="tr-TR")
        except Exception:
            return None
    return None


def listen(timeout: float = 5.0, phrase_limit: float = 10.0) -> str | None:
    """Mikrofonu dinle ve metne çevir. Başarısızsa None."""
    if not available():
        return None
    try:
        import speech_recognition as sr

        rec = sr.Recognizer()
        with sr.Microphone() as source:
            rec.adjust_for_ambient_noise(source, duration=0.4)
            audio = rec.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
        # 1) yerel whisper
        if _whisper_available():
            tmp = Path(tempfile.gettempdir()) / "luka_listen.wav"
            with open(tmp, "wb") as fh:
                fh.write(audio.get_wav_data())
            text = _whisper_from_wav(str(tmp))
            if text:
                return text
        # 2) Google (internet gerekir)
        return rec.recognize_google(audio, language="tr-TR")
    except Exception:
        return None
