"""LUKA — uygulama kontrolü.

Uygulama açar, kapatır, çalışanları listeler.
İzin kontrolü burada YAPILMAZ (config/permissions.py işi).
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

# Yaygın uygulamalar: kullanıcının yazdığı ad → çalıştırılacak dosya
ALIASES: dict[str, str] = {
    "notepad": "notepad.exe",
    "not defteri": "notepad.exe",
    "hesap makinesi": "calc.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "cmd": "cmd.exe",
    "terminal": "cmd.exe",
    "powershell": "powershell.exe",
    "explorer": "explorer.exe",
    "gezgin": "explorer.exe",
    "task manager": "taskmgr.exe",
    "görev yöneticisi": "taskmgr.exe",
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "edge": "msedge.exe",
    "firefox": "firefox.exe",
    "code": "code.cmd",
    "vs code": "code.cmd",
    "spotify": "spotify.exe",
}


def _normalize(name: str) -> str:
    return name.strip().lower().replace("'", "").replace("’", "")


def resolve(name: str) -> str:
    """Kullanıcı adını çalıştırılabilir dosyaya çevir."""
    raw = name.strip()
    key = _normalize(raw)
    if key in ALIASES:
        return ALIASES[key]

    # "chrome'u" / "notepad'i" gibi ekleri kırp (yalnızca kesme işareti varsa)
    for suffix in ("'u", "'yu", "'yı", "'i", "'yi", "'ü", "'yü"):
        if key.endswith(suffix):
            stem = key[: -len(suffix)]
            if stem in ALIASES:
                return ALIASES[stem]
            break

    # "chromeyi" / "chromeu" gibi bitişik haller: yalnızca bilinen ad eşleşirse
    for alias in ALIASES:
        if len(alias) >= 4 and key.startswith(alias) and len(key) <= len(alias) + 3:
            return ALIASES[alias]
    return raw


def open_app(name: str) -> tuple[bool, str]:
    target = resolve(name)
    if not target:
        return False, "Hangi uygulamayı açmamı istersin?"
    try:
        subprocess.Popen(  # parametre listesi — shell yok
            [target],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "DETACHED_PROCESS", 0),
        )
        return True, f"{name} açılıyor."
    except FileNotFoundError:
        return False, f"'{name}' adlı uygulamayı bulamadım."
    except Exception as exc:
        return False, f"'{name}' açılamadı: {exc}"


def close_app(name: str) -> tuple[bool, str]:
    target = Path(resolve(name)).stem
    try:
        result = subprocess.run(
            ["taskkill", "/IM", f"{target}.exe", "/F"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception as exc:
        return False, f"'{name}' kapatılamadı: {exc}"
    if result.returncode == 0:
        return True, f"{name} kapatıldı."
    return False, f"'{name}' çalışmıyor olabilir."


def list_running(limit: int = 20) -> list[str]:
    try:
        import psutil

        names: list[str] = []
        for proc in psutil.process_iter(["name"]):
            n = proc.info.get("name") or ""
            if n and n not in names:
                names.append(n)
        return sorted(names)[:limit]
    except Exception:
        return []
