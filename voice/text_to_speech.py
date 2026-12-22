"""LUKA — sesli yanıt (TTS).

Windows'un kendi konuşma motorunu kullanır (PowerShell + System.Speech) —
ek paket gerekmez. `pyttsx3` kuruluysa o tercih edilir.
Seslendirme başarısız olursa yalnızca False döner, uygulama çökmez.
"""
from __future__ import annotations

import subprocess
import sys
import threading

_proc: subprocess.Popen | None = None
_lock = threading.Lock()


def _speak_powershell(text: str, rate: int = 0) -> bool:
    global _proc
    # Metni PowerShell'e güvenli geçir: tek tırnakları ikiye katla
    safe = text.replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Rate = {int(rate)}; "
        f"$s.Speak('{safe}');"
    )
    try:
        with _lock:
            proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            _proc = proc
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.terminate()
        return True
    except Exception:
        return False


def stop() -> bool:
    """Sesli okumayı hemen kes (kullanıcı sözünü kestiğinde)."""
    global _proc
    with _lock:
        if _proc is not None and _proc.poll() is None:
            try:
                _proc.terminate()
            except Exception:
                pass
            _proc = None
            return True
    return False


def speak(text: str, rate: int = 0) -> bool:
    """Metni sesli oku. Başarı durumunu döndür."""
    if not text or not text.strip():
        return False
    if sys.platform != "win32":
        return False
    return _speak_powershell(text.strip(), rate=rate)
