"""LUKA — komut yorumlama ve yönlendirme.

Metni niyete çevirir, doğru modüle yönlendirir.
İşlemi fiilen yapmaz; onu araçlar ve yapay zekâ yapar.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Command:
    raw: str
    intent: str
    args: dict[str, str] = field(default_factory=dict)
    source: str = "text"


# Niyet sözlüğü: (niyet, anahtar kelimeler)
_INTENTS: list[tuple[str, tuple[str, ...]]] = [
    ("greeting", ("merhaba", "selam", "günaydın", "iyi akşamlar", "hello")),
    # "LUKA'yı kapat" / "oturumu bitir" önce gelir: "kapat" diye uygulama kapatmaya gitmesin
    ("exit", ("luka'yı kapat", "lukayı kapat", "oturumu bitir", "oturumu kapat",
              "kapat kendini", "görüşürüz", "hoşça kal", "çık")),
    ("time", ("saat kaç", "saati söyle", "şu an saat", "saat")),
    ("date", ("tarih ne", "bugün ayın kaçı", "bugün günlerden ne", "tarih")),
    ("system_info", ("sistem durumu", "sistem bilgisi", "ram", "cpu", "disk", "pil")),
    # Hafıza yönetimi (Faz 4) — "hatırla"dan ÖNCE: soru cümleleri kayıt sayılmasın
    ("memory_list", ("hakkımda ne biliyorsun", "neler biliyorsun", "hafızanda neler var",
                     "hafızayı göster", "hatırladıklarını göster", "hafıza listesi")),
    ("memory_show_subject", ("hakkında kaydettiğin", "hakkında ne biliyorsun", "hakkında bilgi")),
    ("memory_search", ("hatırlıyor musun", "hafızada", "ne biliyorsun")),
    ("remember", ("hatırla", "unutma", "kaydet")),
    ("memory_delete", ("bu bilgiyi sil", "bunu unut", "artık hatırlama", "hafızadan sil",
                       "kaydı sil", "bilgiyi sil", "bilgisini sil", "sil bunu")),
    ("memory_correct", ("şu bilgiyi düzelt", "bilgiyi düzelt", "bunu düzelt", "yanlış hatırlıyorsun",
                        "şunu düzelt")),
    ("memory_pause", ("hafızayı durdur", "hafızayı geçici olarak durdur", "hafızayı kapat",
                      "hafızayı duraklat")),
    ("memory_resume", ("hafızayı aç", "hafızayı devam ettir", "hafızayı sürdür")),
    ("list_apps", ("çalışan uygulama", "açık uygulama", "ne açık")),
    ("web_search", ("ara:", "ara ", "internette ara", "google")),
    # "aç"/"kapat" yalnızca cümle sonunda hedef fiili olarak sayılır;
    # "kaç?", "açık", "açıklama" gibi kelimeleri yakalamasın.
    ("open_app", (" aç", " aç.", " aç?", "aç ", "başlat", "çalıştır")),
    ("close_app", (" kapat", " kapat.", " kapat?", "kapat ", "durdur")),
    ("help", ("yardım", "ne yapabilirsin", "komutlar")),
]

# Tek başına "aç" / "kapat" (hedefsiz) en sonda dener; diğer niyetleri ezmez.
_BARE_INTENTS: list[tuple[str, tuple[str, ...]]] = [
    ("open_app", ("aç",)),
    ("close_app", ("kapat",)),
]

# "Luka, saat kaç" / "luka saat kaç" → uyandırma kelimesi atılır.
# Ama "LUKA'yı kapat" gibi iyelik/ek alan haller korunur (tüm cümle eşleşsin).
_WAKE = re.compile(r"^\s*(luka)(?:\s*[,:]\s*|\s+)", re.IGNORECASE)


def detect_intent(text: str) -> Command:
    lowered = text.strip().lower()
    if _WAKE.match(lowered):
        lowered = _WAKE.sub("", lowered)
    for intent, keywords in _INTENTS:
        for kw in keywords:
            if kw in lowered:
                return Command(raw=text, intent=intent, args=_extract_args(intent, lowered))
    # Tek başına "aç" / "kapat": yalnızca tüm cümle o kelimeyse
    for intent, keywords in _BARE_INTENTS:
        if lowered in keywords:
            return Command(raw=text, intent=intent, args=_extract_args(intent, lowered))
    return Command(raw=text, intent="unknown")


def _extract_args(intent: str, lowered: str) -> dict[str, str]:
    if intent in {"open_app", "close_app"}:
        for prefix in ("aç ", "başlat ", "çalıştır ", "kapat ", "durdur "):
            if lowered.startswith(prefix):
                return {"target": lowered[len(prefix):].strip()}
        for sep in (" aç", " kapat"):
            if sep in lowered:
                target = lowered.replace(sep, "").strip()
                # "şimdi VS Code'u aç" / "bana steam aç" → baştaki dolgu kelimeleri at
                changed = True
                while changed:
                    changed = False
                    for filler in ("şimdi ", "hemen ", "lütfen ", "bana ", "benim için "):
                        if target.startswith(filler):
                            target = target[len(filler):]
                            changed = True
                # "Chrome'u aç" → hedef "chrome", ekleri tools/application_control çözer
                for case in ("'u", "'yu", "'yı", "'i", "'yi", "'ü", "'yü"):
                    if target.endswith(case):
                        target = target[: -len(case)]
                        break
                return {"target": target}
    if intent == "web_search":
        for prefix in ("ara:", "ara ", "internette ara ", "google "):
            if lowered.startswith(prefix):
                return {"query": lowered[len(prefix):].strip()}
        for suffix in ("'da ara", "'de ara", " da ara", " de ara", "'da google", "'de google"):
            if lowered.endswith(suffix):
                query = lowered[: -len(suffix)].strip()
                # "Google'da ara" → arama motorunun kendisi sorgu değil
                return {"query": "" if query in ("google", "") else query}
        # "Google'da hava durumu ara" → hava durumu
        cleaned = lowered.replace("google'da", "").replace("google'de", "").replace("ara", "").strip()
        return {"query": cleaned}
    if intent == "remember":
        for prefix in ("hatırla ", "hatırla:", "unutma ", "kaydet ", "kaydet:"):
            if lowered.startswith(prefix):
                return {"content": lowered[len(prefix):].strip()}
    if intent == "memory_search":
        for prefix in ("hatırlıyor musun ", "hafızada ara ", "hafızada "):
            if lowered.startswith(prefix):
                return {"query": lowered[len(prefix):].strip(" ?")}
    if intent == "memory_show_subject":
        # "ahmet hakkında kaydettiğin bilgileri göster" → subject = ahmet
        for sep in (" hakkında", " hakkinda"):
            if sep in lowered:
                return {"subject": lowered.split(sep)[0].strip(" ,.'")}
    if intent == "memory_delete":
        # "ahmet'in doğum günü bilgisini sil" → query
        cleaned = lowered
        for w in ("bu bilgiyi sil", "bunu unut", "artık hatırlama", "hafızadan sil",
                  "kaydı sil", "bilgiyi sil", "bilgisini sil", "sil bunu"):
            cleaned = cleaned.replace(w, "")
        return {"query": cleaned.strip(" ,.'?")}
    if intent == "memory_correct":
        return {"query": lowered.replace("şu bilgiyi düzelt", "").replace("bilgiyi düzelt", "")
                .replace("bunu düzelt", "").replace("yanlış hatırlıyorsun", "")
                .replace("şunu düzelt", "").strip(" ,.'?")}
    return {}


class CommandHandler:
    def handle(self, text: str, source: str = "text") -> Command:
        command = detect_intent(text)
        command.source = source
        return command
