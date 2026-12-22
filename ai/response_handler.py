"""LUKA — model cevaplarını işleyen yardımcı.

Model çıktısını kullanıcıya verilecek biçime getirir:
  * baş/son boşlukları atar,
  * markdown kalıntılarını temizler (kod blokları hariç),
  * sesli okumaya uygun kısaltma yapar,
  * çok uzun cevapları sınırlar,
  * hata durumunda anlamlı mesaj döner.
"""
from __future__ import annotations

import re

MAX_TEXT_LENGTH = 4000
MAX_VOICE_LENGTH = 400

_CODE_FENCE_RE = re.compile(r"```(?:[a-zA-Z0-9_+-]*)\n?", re.MULTILINE)
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ITALIC_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")
_HEADING_RE = re.compile(r"^#{1,6}\s*", re.MULTILINE)
_BULLET_RE = re.compile(r"^\s*[-*]\s+", re.MULTILINE)


def clean(text: str | None) -> str:
    """Model çıktısını temizle. Boşsa boş string."""
    if not text:
        return ""
    out = text.replace("\r\n", "\n").strip()
    # kod bloklarını koru, çitleri at
    out = _CODE_FENCE_RE.sub("", out)
    out = _BOLD_RE.sub(r"\1", out)
    out = _ITALIC_RE.sub(r"\1", out)
    out = _HEADING_RE.sub("", out)
    out = _BULLET_RE.sub("• ", out)
    # aynı boşlukları sıkıştır
    out = re.sub(r"[ \t]+\n", "\n", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def for_voice(text: str | None) -> str:
    """Sesli okumaya uygun hale getir: kısa, madde işaretsiz, tek akış."""
    out = clean(text)
    if not out:
        return ""
    out = out.replace("• ", "")
    out = re.sub(r"\n+", ". ", out)
    out = re.sub(r"\s{2,}", " ", out)
    out = out.replace("...", "…")
    if len(out) > MAX_VOICE_LENGTH:
        cut = out[:MAX_VOICE_LENGTH]
        last = cut.rfind(".")
        body = cut[: last + 1] if last > 100 else cut.rstrip()
        suffix = " Devamını yazılı olarak görebilirsiniz."
        out = body[: MAX_VOICE_LENGTH - len(suffix)].rstrip() + suffix
    return out.strip()


def truncate(text: str, limit: int = MAX_TEXT_LENGTH) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    last = cut.rfind(" ")
    return (cut[:last] if last > limit * 0.6 else cut).rstrip() + " …"


def finalize(text: str | None, limit: int = MAX_TEXT_LENGTH) -> str | None:
    """Temizle + sınırla. Boşsa None döner (çağıran yedek mesaja düşer)."""
    out = clean(text)
    if not out:
        return None
    return truncate(out, limit)
