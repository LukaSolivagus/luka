"""LUKA — güncelleme altyapısı (Faz 5.7).

GitHub deposundaki son sürüm etiketiyle yerel sürümü karşılaştırır,
güncelleme varsa haber verir. İndirme/kurulum kullanıcı onayıyla yapılır.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

VERSION = "1.0.0"
REPO = os.getenv("LUKA_UPDATE_REPO", "LukaSolivagus/luka")


@dataclass
class UpdateInfo:
    available: bool
    current: str
    latest: str
    url: str = ""
    notes: str = ""


def _version_tuple(text: str) -> tuple[int, ...]:
    parts = []
    for chunk in (text or "").strip().lstrip("vV").split("."):
        try:
            parts.append(int("".join(c for c in chunk if c.isdigit()) or 0))
        except Exception:
            parts.append(0)
    return tuple(parts) or (0,)


def check(timeout: float = 6.0) -> UpdateInfo:
    """GitHub'daki son etiketi sor. Ağ yoksa güncelleme yok der."""
    try:
        import httpx
    except Exception:
        return UpdateInfo(False, VERSION, VERSION)
    try:
        r = httpx.get(f"https://api.github.com/repos/{REPO}/releases/latest",
                      timeout=timeout, headers={"User-Agent": "Luka/1.0"})
        if r.status_code != 200:
            return UpdateInfo(False, VERSION, VERSION)
        data = r.json()
    except Exception:
        return UpdateInfo(False, VERSION, VERSION)

    latest = (data.get("tag_name") or "").strip()
    if not latest:
        return UpdateInfo(False, VERSION, VERSION)
    newer = _version_tuple(latest) > _version_tuple(VERSION)
    return UpdateInfo(newer, VERSION, latest, data.get("html_url", ""),
                      (data.get("body") or "")[:300])


def describe() -> str:
    info = check()
    if info.available:
        return (f"Yeni sürüm var efendim: {info.latest} (şu an {info.current}). "
                f"İndirmek için: {info.url}")
    return f"Luka güncel efendim (sürüm {info.current})."
