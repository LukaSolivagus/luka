"""LUKA — akıllı model yönlendirici.

Hangi isteğin yerel (Ollama) ya da bulut modeliyle yanıtlanacağına karar verir.

Karar kriterleri:
  * İnternet var mı?
  * Yerel model kullanılabilir mi?
  * Bulut anahtarı/erişimi var mı?
  * İsteğin zorluğu (uzunluk, karmaşıklık, kod/analiz işareti)
  * Kullanıcının yerel çalışma tercihi (settings.AI_PREFER_LOCAL)
  * Gizlilik: hassas kelimeler içeren istekler buluta gönderilmez
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from config import settings

# Karmaşık istek işaretleri (uzun analiz, kod, çeviri, plan)
_COMPLEX_HINTS = (
    "analiz", "karşılaştır", "plan", "adım adım", "detaylı", "açıkla", "özetle",
    "kod yaz", "python", "javascript", "algoritma", "hesapla", "rapor",
    "makale", "kompozisyon", "çevir", "translate", "debug", "hata ayıkla",
)

# Gizlilik: buluta gitmemesi gereken istek işaretleri
_PRIVATE_HINTS = (
    "şifre", "parola", "password", "kredi kart", "tc kimlik", "iban",
    "api key", "token", "özel", "gizli", "sağlık", "doktor", "ilaç",
)

_WORD_RE = re.compile(r"\w+", re.UNICODE)


@dataclass
class RouteDecision:
    provider: str        # "local" | "cloud" | "none"
    reason: str          # kısa gerekçe (log için)
    complex_task: bool = False


def _complexity(prompt: str) -> bool:
    """İstek yerel model için karmaşık mı?"""
    text = (prompt or "").lower()
    if len(text) > 240:
        return True
    if len(_WORD_RE.findall(text)) > 40:
        return True
    return any(hint in text for hint in _COMPLEX_HINTS)


def _private(prompt: str) -> bool:
    text = (prompt or "").lower()
    return any(hint in text for hint in _PRIVATE_HINTS)


def choose(
    prompt: str,
    local_ok: bool,
    cloud_ok: bool,
    online: bool = True,
    prefer_local: bool | None = None,
) -> RouteDecision:
    """Karar ver: yerel / bulut / yok."""
    complex_task = _complexity(prompt)
    want_local = settings.AI_PREFER_LOCAL if prefer_local is None else prefer_local

    # 1) Yerel yoksa → bulut (varsa)
    if not local_ok:
        if cloud_ok and online:
            return RouteDecision("cloud", "yerel yok", complex_task)
        return RouteDecision("none", "sağlayıcı yok", complex_task)

    # 2) Kullanıcı yereli tercih ediyorsa → yerel
    if want_local:
        return RouteDecision("local", "yerel tercih", complex_task)

    # 3) İnternet yoksa / bulut yoksa → yerel
    if not online:
        return RouteDecision("local", "internet yok", complex_task)
    if not cloud_ok:
        return RouteDecision("local", "bulut yok", complex_task)

    # 4) Gizli istek → yerel
    if _private(prompt):
        return RouteDecision("local", "gizli içerik", complex_task)

    # 5) Karmaşık istek → bulut, basit → yerel
    if complex_task:
        return RouteDecision("cloud", "karmaşık görev", complex_task)
    return RouteDecision("local", "basit görev", complex_task)


def is_online(timeout: float = 1.5) -> bool:
    """İnternet bağlantısı var mı? (hızlı DNS denemesi)"""
    try:
        import socket

        socket.setdefaulttimeout(timeout)
        socket.gethostbyname("api.openai.com")
        return True
    except Exception:
        return False
    finally:
        try:
            import socket

            socket.setdefaulttimeout(None)
        except Exception:
            pass
