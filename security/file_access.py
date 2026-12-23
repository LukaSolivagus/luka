"""LUKA — dosya erişim sınırları (Faz 5.3).

LUKA'nın hangi klasörlerde çalışabileceğini belirler. Varsayılan olarak
yalnızca kullanıcının belgelediği alanlar (Belgeler, Masaüstü, İndirilenler,
Luka klasörü) ve açıkça izin verilen kökler erişilebilir. Sistem klasörleri
(Windows, Program Files, C:\\ kökü) yasaktır.
"""
from __future__ import annotations

import os
from pathlib import Path

from config import settings


def _home() -> Path:
    return Path.home()


# İzin verilen kökler (kullanıcı kendi listesini ekleyebilir)
def allowed_roots() -> list[Path]:
    roots = [
        settings.ROOT_DIR,
        settings.DATA_DIR,
        _home() / "Documents",
        _home() / "Desktop",
        _home() / "Downloads",
        _home() / "Belgeler",
        _home() / "Masaüstü",
        _home() / "İndirilenler",
    ]
    extra = os.getenv("LUKA_ALLOWED_ROOTS", "")
    for item in extra.split(";"):
        item = item.strip()
        if item:
            roots.append(Path(item))
    out: list[Path] = []
    for r in roots:
        try:
            out.append(r.resolve())
        except Exception:
            continue
    return out


# Kesinlikle yasak kökler
DENIED_ROOTS = [
    Path("C:/Windows"),
    Path("C:/Program Files"),
    Path("C:/Program Files (x86)"),
    Path("C:/ProgramData"),
]


class AccessDenied(Exception):
    """Dosya erişim sınırı ihlali."""


def _resolve(path: str | Path) -> Path:
    p = Path(path).expanduser()
    try:
        return p.resolve()
    except Exception:
        return p.absolute()


def is_allowed(path: str | Path) -> bool:
    """Yol izinli bir kökün içinde mi ve yasak bir kökte değil mi?"""
    target = _resolve(path)
    for denied in DENIED_ROOTS:
        try:
            denied = denied.resolve()
        except Exception:
            continue
        if target == denied or denied in target.parents:
            return False
    for root in allowed_roots():
        if target == root or root in target.parents:
            return True
    return False


def require(path: str | Path) -> Path:
    """İzin yoksa AccessDenied fırlat, varsa çözülmüş yolu döndür."""
    if not is_allowed(path):
        raise AccessDenied(
            f"'{path}' için erişim izni yok efendim. "
            "Yalnızca Belgeler, Masaüstü, İndirilenler ve Luka klasöründe çalışabilirim."
        )
    return _resolve(path)


def describe() -> str:
    """İzinli alanların kısa listesi (ayarlar paneli için)."""
    return "\n".join(f"- {r}" for r in allowed_roots())
