"""LUKA — konuşma metni düzeltme (Faz 3.5+).

Whisper çıktısı yazılı metin değil, konuşulan cümledir. Burada:
  * yaygın yanlış yazımları düzeltiriz ("luka" → "Luka"),
  * sayıları/kelimeleri normalize ederiz ("saat kaç" → "saat kaç"),
  * sesli harf düşmesi / ek hatalarını tolere ederiz,
  * komut olmayan konuşma cümlelerini olduğu gibi bırakırız.
"""
from __future__ import annotations

import re

# Whisper'ın Türkçe'de sık karıştırdığı kelimeler
_FIXES: list[tuple[str, str]] = [
    # "luka kapat" / "luka kapat kendini" → çıkış niyeti
    (r"\bluka'?y?[ıi]?\s*kapat(\s+kendini)?\b", "luka'yı kapat"),
    # Whisper'ın "kaç"ı "kac" yazması
    (r"\bsaat\s*kac\b", "saat kaç"),
    (r"\bluka'?ya\s*kadar\b", "luka"),
    (r"\bluka\b", "luka"),
    (r"\bhesap\s*mak[ıi]n[a-zçğıöşü]*\b", "hesap makinesi"),
    (r"\bnot\s*defter[iİ]\b", "not defteri"),
    (r"\bgoo?gle'?da\b", "google'da"),
    (r"\bvs\s*code'?[uü]\b", "vs code"),
    (r"\bvisual\s*studio\s*code\b", "vs code"),
]

# Cümle başı/ortası "luka" → uyandırma kelimesi
_WAKE_RE = re.compile(r"\bluka\b", re.IGNORECASE)


def normalize(text: str) -> str:
    """Konuşmadan gelen metni komut sistemine hazır hale getir."""
    if not text:
        return ""
    out = " ".join(text.strip().split())
    out = out.strip(" .,!?:;")
    lowered = out.lower()
    for pattern, repl in _FIXES:
        lowered = re.sub(pattern, repl, lowered, flags=re.IGNORECASE)
    # baştaki "luka" + virgül/boşluk korunur, gerisi temiz
    lowered = re.sub(r"^\s*luka\s*[,:]\s*", "luka, ", lowered)
    return lowered.strip()


def is_command_like(text: str) -> bool:
    """Metin bir komut gibi mi (yoksa serbest sohbet mi)?"""
    t = (text or "").lower()
    cues = ("aç", "kapat", "saat", "tarih", "ara", "hatırla", "sistem", "hesap",
            "yardım", "çık", "oturum", "merhaba", "selam")
    # kelime sınırına bak: "açıklama" içindeki "aç" komut sayılmasın
    words = set(re.findall(r"\w+", t))
    for cue in cues:
        if cue in words or cue in t.split():
            return True
        if any(w.startswith(cue) and len(cue) > 3 for w in words):
            return True
    return False
