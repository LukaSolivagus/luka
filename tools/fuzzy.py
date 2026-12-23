"""LUKA — bulanık uygulama adı eşleştirme (Faz 4 / akıllı anlama).

Kullanıcı uygulama adını yanlış yazarsa ("gople", "gogle", "whatsapp" → "whatsp")
en yakın gerçek uygulamayı bulur ve "Google mi demek istediniz?" diye sorar.
"""
from __future__ import annotations

from difflib import SequenceMatcher
from typing import Iterable


def similarity(a: str, b: str) -> float:
    """0..1 arası benzerlik (yazım hatası toleranslı)."""
    a = (a or "").strip().lower()
    b = (b or "").strip().lower()
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    # kısmi başlangıç eşleşmesi ("whats" → "whatsapp")
    if a.startswith(b) or b.startswith(a):
        return 0.85
    # "gople" → "google": harf tekrarı/eksikliği
    ratio = SequenceMatcher(None, a, b).ratio()
    # ilk 2 harf aynıysa biraz yükselt (yazım hatası çoğunlukla ortada olur)
    if len(a) >= 3 and len(b) >= 3 and a[:2] == b[:2]:
        ratio = min(1.0, ratio + 0.12)
    return ratio


def closest(name: str, candidates: Iterable[str], threshold: float = 0.6) -> tuple[str | None, float]:
    """En yakın adayı döndür: (ad, benzerlik). Eşiğin altındaysa (None, 0).

    Çok kelimeli adaylarda ("google chrome") kullanıcı tek kelime yazmış olabilir;
    her kelimeyle ayrı ayrı da karşılaştırılır.
    """
    best: str | None = None
    best_score = 0.0
    for cand in candidates:
        score = similarity(name, cand)
        for part in cand.split():
            score = max(score, similarity(name, part))
        if score > best_score:
            best, best_score = cand, score
    if best_score >= threshold:
        return best, round(best_score, 3)
    return None, 0.0
