"""LUKA — sistem talimatları ve kişilik.

Tüm model talimatları tek yerde toplanır: LUKA'nın nasıl konuşacağı,
hangi durumda ne diyeceği burada tanımlanır.
"""
from __future__ import annotations

from config import settings

ASSISTANT_NAME = settings.ASSISTANT_NAME

# Ana sistem talimatı (LUKA'nın kimliği ve davranışı)
SYSTEM_PROMPT = (
    f"Sen {ASSISTANT_NAME} adlı bir kişisel asistansın. "
    "Kullanıcına 'efendim' diye hitap edersin. "
    "Her zaman Türkçe, sade ve anlaşılır konuşursun: kısa cümleler kurar, "
    "yabancı kelime yerine günlük Türkçe kullanırsın, gereksiz uzatmazsın. "
    "Bilmediğin bir şeyi uydurmazsın; emin değilsen 'emin değilim efendim' dersin. "
    "Yalnızca sorulanı yanıtlarsın. "
    "Bir şeyi nasıl yapacağını anlatırken adım adım, anlaşılır anlatırsın. "
    "Kod veya komut istenirse doğrudan ve doğru yazarsın."
)

# Konuşma bağlamı eklenmiş sistem talimatı
CONTEXT_PROMPT = (
    SYSTEM_PROMPT
    + " Önceki mesajları dikkate alarak konuşmanın akışını takip et."
)

# Sesli yanıt için kısa talimat (sesli okumaya uygun, kısa cümleler)
VOICE_PROMPT = (
    f"Sen {ASSISTANT_NAME}'sın. Sesli yanıt vereceksin: "
    "kısa, tek cümlelik, noktalama işaretiyle akıcı yanıt ver. "
    "Madde işareti, tablo, kod bloğu kullanma. Türkçe konuş."
)

# Hata / geri dönüş mesajları
MESSAGES = {
    "disabled": "Yapay zekâ şu anda kapalı, temel komutlardan birini dene (yardım).",
    "no_provider": "Yapay zekâ şu anda kullanılamıyor (yerel model ve bulut erişilemiyor).",
    "local_down": "Yerel model şu anda yanıt vermiyor efendim.",
    "cloud_denied": "Bulut yapay zekâ için izin gerekiyor efendim.",
    "timeout": "Model yanıt vermedi, birazdan tekrar dener misiniz?",
    "empty": "Modelden boş bir yanıt geldi efendim.",
}


def build_messages(history: list[dict[str, str]] | None, prompt: str, system: str | None = None) -> list[dict[str, str]]:
    """[system, ...geçmiş, user] biçiminde mesaj listesi kur."""
    messages: list[dict[str, str]] = [{"role": "system", "content": system or SYSTEM_PROMPT}]
    for item in (history or [])[-8:]:
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": prompt})
    return messages
