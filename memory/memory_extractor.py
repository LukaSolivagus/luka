"""LUKA — konuşmadan hatırlanabilir bilgi çıkarma (Faz 4.4).

Kullanıcının serbest cümlesinden hangi bilginin kaydedilmeye değer olduğunu
belirler: kişi + tarih (doğum günü), tercih, proje, olay, not.

Kurallı çalışır (yapay zekâ gerekmez) → internet olmadan da çalışır.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from memory.memory_types import MemoryKind

# "Ahmet'in doğum günü 15 Mayıs" gibi kalıplar
_BIRTHDAY_RE = re.compile(
    r"(?P<subject>[A-ZÇĞİÖŞÜ][\wçğıöşüÇĞİÖŞÜ]*?)"
    r"(?:'?(?:n[ıiuü]n|[ıiuü]n|[ıiuü]|n[ıiuü]))?\s+"
    r"doğum\s*gün[üu][^.,;]*?(?P<date>\d{1,2}\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+|\d{1,2}[./]\d{1,2}[./]\d{2,4})",
    re.IGNORECASE,
)
_BIRTHDAY2_RE = re.compile(
    r"(?P<subject>[\wçğıöşüÇĞİÖŞÜ]+)'?[ıi]?n?\s+doğum\s*gün[üu]\s+(?P<date>\d{1,2}\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+|\d{1,2}[./]\d{1,2})",
    re.IGNORECASE,
)

# "Benim için ... önemli", "tercih ederim", "... sevmem"
_PREF_RE = re.compile(r"(ben|benim)\b.*(sev|tercih|hoşlan|istem|istiyorum|önemli)", re.IGNORECASE)

# Proje kalıbı: "Luka projesi", "X projesinde çalışıyoruz"
_PROJECT_RE = re.compile(r"(?P<subject>[\wçğıöşüÇĞİÖŞÜ]+)\s+proje", re.IGNORECASE)

# Olay/randevu: "15 Mayıs'ta toplantı"
_EVENT_RE = re.compile(
    r"(?P<date>\d{1,2}\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+|\d{1,2}[./]\d{1,2})[^.,;]*?"
    r"(toplantı|randevu|etkinlik|görüşme|sınav|düğün|doğum günü)",
    re.IGNORECASE,
)


@dataclass
class Extracted:
    content: str
    kind: str
    subject: str = ""
    confidence: float = 0.7
    reason: str = ""


def extract(text: str) -> Extracted | None:
    """Cümleden hatırlanabilir bilgi çıkar. Yoksa None."""
    t = (text or "").strip()
    if not t or "?" in t:
        return None
    # zaten açık "hatırla" komutu varsa bunu çıkarma (o ayrı yoldan kaydedilir)
    if t.lower().startswith(("hatırla", "unutma", "kaydet")):
        return None

    m = _BIRTHDAY_RE.search(t) or _BIRTHDAY2_RE.search(t)
    if m:
        subject = m.group("subject").strip().capitalize()
        date = " ".join(m.group("date").split())
        # "Ahmetin doğum günü" → iyelik eki ayrılır: "Ahmet'in doğum günü"
        base = subject
        low = base.lower()
        if low.endswith(("nin", "nın", "nun", "nün")) and len(base) > 5:
            base = base[:-3]
        elif low.endswith(("in", "ın", "un", "ün")) and len(base) > 4:
            base = base[:-2]
        # "Ayşe'nin" → kesme işaretiyle gelen iyelik eki zaten ayrılmış olur
        base = base.split("'")[0]
        # Türkçe iyelik eki: kalın ünlü → ın/un, ince → in/ün (son ünlüye bak)
        vowels = [c for c in base.lower() if c in "aeıioöuü"]
        last_v = vowels[-1] if vowels else "i"
        if last_v in "aı":
            suffix = "ın"
        elif last_v in "ou":
            suffix = "un"
        elif last_v in "ei":
            suffix = "in"
        else:
            suffix = "ün"
        content = f"{base}'{suffix} doğum günü {date}"
        return Extracted(
            content=content,
            kind=MemoryKind.EVENT.value,
            subject=base.lower(),
            confidence=0.9,
            reason="doğum günü kalıbı",
        )

    m = _EVENT_RE.search(t)
    if m:
        return Extracted(
            content=t,
            kind=MemoryKind.EVENT.value,
            subject="",
            confidence=0.75,
            reason="olay/tarih kalıbı",
        )

    m = _PROJECT_RE.search(t)
    if m:
        subject = m.group("subject").strip().capitalize()
        return Extracted(
            content=t,
            kind=MemoryKind.PROJECT.value,
            subject=subject.lower(),
            confidence=0.7,
            reason="proje kalıbı",
        )

    if _PREF_RE.search(t):
        return Extracted(
            content=t,
            kind=MemoryKind.PERSONAL.value,
            subject="ben",
            confidence=0.65,
            reason="tercih kalıbı",
        )

    return None
