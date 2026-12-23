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
    # Çok adımlı görev: "X aç, Y incele ve Z özetle" → otomasyon (en önce)
    ("task_run", ("görev çalıştır", "adımları çalıştır", "araştırma dosyamı aç",
                  " ve özetle", ", notları incele", "notları incele")),
    ("greeting", ("merhaba", "selam", "günaydın", "iyi akşamlar", "hello")),
    # "LUKA'yı kapat" / "oturumu bitir" önce gelir: "kapat" diye uygulama kapatmaya gitmesin
    ("exit", ("luka'yı kapat", "lukayı kapat", "oturumu bitir", "oturumu kapat",
              "kapat kendini", "görüşürüz", "hoşça kal", "çık")),
    ("time", ("saat kaç", "saati söyle", "şu an saat", "saat")),
    ("date", ("tarih ne", "bugün ayın kaçı", "bugün günlerden ne", "tarih")),
    ("system_info", ("sistem durumu", "sistem bilgisi", "ram", "cpu", "disk", "pil")),
    # Sistem eylemleri (izin kapısı: CONFIRM)
    ("volume", ("ses seviyesi", "sesi aç", "sesi kıs", "ses yükselt", "sesi kapat", "ses ")),
    ("lock", ("bilgisayarı kilitle", "ekranı kilitle", "kilitle")),
    ("sleep", ("uykuya al", "bilgisayarı uyut", "uyut")),
    ("shutdown", ("bilgisayarı kapat", "bilgisayarı yeniden başlat", "yeniden başlat")),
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
    ("file_search", ("dosya ara", "dosyalarda ara", "dosya bul")),
    # "google'da ara", "google'da hava durumu ara" → arama; "google'u aç" → uygulama
    ("web_search", ("ara:", "internette ara", "google'da ara", "google'da", "web'de ara",
                    "ara ", " ara")),
    # "aç"/"kapat" yalnızca cümle sonunda hedef fiili olarak sayılır;
    # "kaç?", "açık", "açıklama" gibi kelimeleri yakalamasın.
    ("open_app", (" aç", " aç.", " aç?", "aç ", "başlat", "çalıştır")),
    ("close_app", (" kapat", " kapat.", " kapat?", "kapat ", "durdur")),
    # Faz 5 — dosya, otomasyon, entegrasyon
    ("file_list", ("klasörünü listele", "klasördeki dosyaları", "klasörü göster",
                   "dosyaları listele", "klasöründe neler var", "klasörü listele")),
    ("file_read", ("dosyasını oku", "dosyayı oku", "dosyasını incele", "dosyasını aç ve oku")),
    ("folder_summary", ("klasörünü özetle", "dosyaları özetle", "klasör özeti")),
    ("task_run", ("araştırma dosyamı aç", "görev çalıştır", "adımları çalıştır")),
    ("task_list", ("görevlerim", "görev listesi", "bekleyen görevler")),
    ("task_add", ("görev ekle", "yeni görev")),
    ("calendar_show", ("takvim", "ajandam", "randevularım", "etkinliklerim")),
    ("calendar_add", ("takvime ekle", "randevu ekle", "etkinlik ekle")),
    ("mail_draft", ("taslak hazırla", "mail taslağı", "e-posta taslağı")),
    ("google_connect", ("google bağlan", "google hesabına bağlan", "google'a bağlan",
                        "google hesabı bağla", "google girişi")),
    ("google_status", ("google durumu", "google bağlı mı", "google hesabı")),
    ("google_drive", ("drive'daki dosyalar", "drive dosyaları", "google drive dosyaları",
                      "drive'da ara", "drive'da bul", "drive'daki")),
    ("google_calendar", ("yarınki etkinlikler", "bugünkü etkinlikler", "takvimdeki etkinlikler",
                         "google takvim", "etkinliklerimi söyle")),
    ("google_mail", ("gelen e-postalar", "e-postalarımı özetle", "gelen kutusu",
                     "gmail", "okunmamış e-postalar")),
    ("cloud_status", ("bulut depolama", "bulut durumu", "drive bağlı mı", "dropbox bağlı mı")),
    ("cloud_list", ("buluttaki dosyalar", "bulutu listele", "drive'daki dosyalar")),
    ("cloud_key", ("bulut anahtarı ekle", "drive anahtarı", "dropbox anahtarı", "onedrive anahtarı")),
    ("backup_list", ("yedekleri göster", "yedek listesi", "yedekleri say")),
    ("backup", ("hafızayı yedekle", "yedek al", "yedekle")),
    ("audit_show", ("işlem kayıtları", "son işlemler", "kayıtları göster")),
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
    if intent == "file_list":
        cleaned = lowered
        for w in ("klasörünü listele", "klasördeki dosyaları", "klasörü göster",
                  "dosyaları listele", "klasöründe neler var", "klasörü listele"):
            cleaned = cleaned.replace(w, "")
        return {"folder": cleaned.strip(" ,.'?")}
    if intent == "file_read":
        cleaned = lowered
        for w in ("dosyasını oku", "dosyayı oku", "dosyasını incele", "dosyasını aç ve oku"):
            cleaned = cleaned.replace(w, "")
        return {"file": cleaned.strip(" ,.'?")}
    if intent == "file_search":
        cleaned = lowered
        for w in ("dosya ara", "dosyalarda ara", "dosya bul"):
            cleaned = cleaned.replace(w, "")
        return {"pattern": cleaned.strip(" ,.'?")}
    if intent == "folder_summary":
        cleaned = lowered
        for w in ("klasörünü özetle", "dosyaları özetle", "klasör özeti"):
            cleaned = cleaned.replace(w, "")
        return {"folder": cleaned.strip(" ,.'?")}
    if intent == "task_add":
        cleaned = lowered
        for w in ("görev ekle", "yeni görev"):
            cleaned = cleaned.replace(w, "")
        return {"title": cleaned.strip(" ,.'?")}
    if intent == "web_search":
        # "google'da ara: hava durumu" → baştaki kalıpları at
        cleaned = lowered
        for junk in ("google'da ara:", "google'da ara", "google'da", "google'de",
                     "internette ara", "web'de ara", "ara:"):
            cleaned = cleaned.replace(junk, "")
        cleaned = cleaned.strip()
        # sondaki "ara" fiilini de at ("hava durumu ara" → "hava durumu")
        if cleaned.endswith(" ara"):
            cleaned = cleaned[: -len(" ara")].strip()
        elif cleaned.startswith("ara "):
            cleaned = cleaned[len("ara "):].strip()
        if cleaned and cleaned not in ("ara",):
            return {"query": cleaned.strip(" :")}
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
    if intent == "volume":
        import re as _re
        m = _re.search(r"(\d{1,3})", lowered)
        level = int(m.group(1)) if m else 0
        if "kapat" in lowered:
            level = 0
        elif "kıs" in lowered:
            level = 25
        elif "aç" in lowered or "yükselt" in lowered:
            level = 100
        return {"level": level}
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
