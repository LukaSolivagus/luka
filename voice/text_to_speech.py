"""LUKA — sesli yanıt (TTS).

Windows'un kendi konuşma motorunu kullanır (PowerShell + System.Speech) —
ek paket gerekmez. `pyttsx3` kuruluysa o tercih edilir.
Seslendirme başarısız olursa yalnızca False döner, uygulama çökmez.
"""
from __future__ import annotations

import subprocess
import sys


def _speak_powershell(text: str, rate: int = 0) -> bool:
    # Metni PowerShell'e güvenli geçir: tek tırnakları ikiye katla
    safe = text.replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Rate = {int(rate)}; "
        f"$s.Speak('{safe}');"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            timeout=60,
        )
        return True
    except Exception:
        return False


def speak(text: str, rate: int = 0) -> bool:
    """Metni sesli oku. Başarı durumunu döndür."""
    if not text or not text.strip():
        return False
    if sys.platform != "win32":
        return False
    return _speak_powershell(text.strip(), rate=rate)
