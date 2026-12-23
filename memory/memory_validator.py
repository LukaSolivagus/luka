"""LUKA — hafıza doğrulayıcı (Faz 4.4 / 4.6).

Kaydedilmeden önce bilgiyi denetler:
  * boş/çok kısa bilgi → reddet,
  * hassas bilgi (şifre, kart, TC, API anahtarı) → otomatik KAYDETME,
  * çok düşük güven → kaydetme, sor.
"""
from __future__ import annotations

import re

# Otomatik kaydedilmemesi gereken hassas kalıplar
_SENSITIVE_PATTERNS = (
    r"şifre", r"parola", r"password", r"passwd",
    r"kredi\s*kart", r"kart\s*numaras", r"cvv", r"son\s*kullanma",
    r"\btc\s*kimlik\b", r"\biban\b", r"\bapi[\s_-]?key\b", r"\btoken\b",
    r"\bsecret\b", r"gizli\s*anahtar", r"\bpin\b",
)
_SENSITIVE_RE = re.compile("|".join(_SENSITIVE_PATTERNS), re.IGNORECASE)

# Çok kısa / anlamsız bilgiler
_MIN_LEN = 4
_STOPWORDS = {"evet", "hayır", "tamam", "ok", "peki", "bilmiyorum", "belki"}


def is_sensitive(text: str) -> bool:
    """Metin hassas bilgi içeriyor mu?"""
    return bool(_SENSITIVE_RE.search(text or ""))


def is_valid(text: str) -> tuple[bool, str]:
    """Kaydedilebilir mi? (durum, gerekçe)"""
    t = (text or "").strip()
    if not t:
        return False, "boş bilgi"
    if len(t) < _MIN_LEN:
        return False, "çok kısa"
    if t.lower() in _STOPWORDS:
        return False, "anlamsız"
    if is_sensitive(t):
        return False, "hassas bilgi (şifre/anahtar) otomatik kaydedilmez"
    return True, "uygun"


def confidence_for(text: str) -> float:
    """Basit güven düzeyi: uzun ve net bilgiler daha güvenilir."""
    t = (text or "").strip()
    if not t:
        return 0.0
    score = 0.5
    if len(t) >= 12:
        score += 0.2
    if len(t) >= 30:
        score += 0.1
    if any(c.isdigit() for c in t):
        score += 0.1
    if "?" in t:
        score -= 0.3  # soru cümlesi bilgi değil
    return round(max(0.0, min(1.0, score)), 2)
