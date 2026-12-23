"""LUKA — uygulama kontrolü.

Uygulama açar, kapatır, çalışanları listeler.
İzin kontrolü burada YAPILMAZ (config/permissions.py işi).

Açma sırası:
  1) Bilinen takma adlar (ALIASES)
  2) İlk kurulumda taranan sistem listesi (data/apps.json — tools/app_scanner.py)
  3) Doğrudan komut adı (PATH'te varsa çalışır)
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from tools import app_scanner

# Yaygın uygulamalar: kullanıcının yazdığı ad → çalıştırılacak dosya
ALIASES: dict[str, str] = {
    "notepad": "notepad.exe",
    "not defteri": "notepad.exe",
    "hesap makinesi": "calc.exe",
    "hesap makinası": "calc.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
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
    "visual studio code": "code.cmd",
    "spotify": "spotify.exe",
    "whatsapp": "whatsapp.exe",
    "steam": "steam.exe",
    "telegram": "telegram.exe",
    "discord": "discord.exe",
    "obs": "obs64.exe",
    "vlc": "vlc.exe",
    "word": "winword.exe",
    "excel": "excel.exe",
    "powerpoint": "powerpnt.exe",
    "ayarlar": "explorer.exe",
}

# Başlat menüsü kısayolu / taranmış yol için özel çözümler
_START_MENU_ALIASES = {
    "whatsapp": "whatsapp",
    "steam": "steam",
    "visual studio code": "visual studio code",
    "google chrome": "google chrome",
}


def _normalize(name: str) -> str:
    # Kesme işareti KORUNUR: "chrome'u" → "chrome'u" (ek kırpma buna göre çalışır)
    return name.strip().lower().replace("’", "'")


def _strip_turkish_suffix(key: str) -> str:
    """'whatsapp i', 'steam i', 'chrome'u' → 'whatsapp', 'steam', 'chrome'."""
    parts = key.split()
    if len(parts) >= 2 and parts[-1] in ("i", "ı", "u", "ü", "yi", "yı", "yu", "yü"):
        return " ".join(parts[:-1])
    return key


def resolve(name: str) -> str:
    """Kullanıcı adını çalıştırılabilir dosyaya (veya kısayola) çevir."""
    raw = name.strip()
    key = _normalize(raw)

    # Takma addan önce taranmış gerçek yol (kısayol/.exe) varsa onu kullan:
    # "steam" → Steam.lnk, "chrome" → chrome.exe gibi.
    try:
        apps = app_scanner.ensure_scanned()
    except Exception:
        apps = {}
    if apps:
        for candidate in (key, _strip_turkish_suffix(key)):
            if candidate in apps and apps[candidate]:
                return apps[candidate]

    if key in ALIASES:
        return ALIASES[key]

    # "chrome'u" / "notepad'i" gibi ekleri kırp
    for suffix in ("'u", "'yu", "'yı", "'i", "'yi", "'ü", "'yü"):
        if key.endswith(suffix):
            stem = key[: -len(suffix)]
            if stem in ALIASES:
                return ALIASES[stem]
            break

    # "chromeyi" / "chromeu" gibi bitişik haller: yalnızca bilinen ad eşleşirse
    flat = key.replace("'", "")
    for alias in ALIASES:
        if len(alias) >= 4 and flat.startswith(alias) and len(flat) <= len(alias) + 3:
            return ALIASES[alias]

    # "whatsapp i" / "steam i" → iyelik eki at
    stripped = _strip_turkish_suffix(key)
    if stripped != key and stripped in ALIASES:
        return ALIASES[stripped]

    # Taranmış sistem listesinden bul (ilk kurulumda apps.json)
    try:
        apps = app_scanner.ensure_scanned()
    except Exception:
        apps = {}
    if apps:
        for candidate in (key, stripped):
            if candidate in apps:
                return apps[candidate]
        # "steam" → "steam" değil "steam.lnk" gibi: kısayol olarak da dene
        for candidate in (key, stripped):
            for app_name, path in apps.items():
                if app_name == candidate and path.lower().endswith(".lnk"):
                    return path
        # kısmi eşleşme: "whatsapp" → "whatsapp.root" gibi
        for app_name, path in apps.items():
            if app_name.startswith(key) or app_name.startswith(stripped):
                return path
        for alias, target in _START_MENU_ALIASES.items():
            if key.startswith(alias) and target in apps:
                return apps[target]

    return raw


def suggest(name: str, threshold: float = 0.6) -> tuple[str | None, float]:
    """Yanlış yazılmış uygulama adına en yakın gerçek uygulamayı bul.

    "gople" → ("google chrome", 0.85). Bulunamazsa (None, 0.0).
    """
    from tools.fuzzy import closest

    candidates: list[str] = list(ALIASES.keys())
    try:
        apps = app_scanner.ensure_scanned()
        candidates += list(apps.keys())
    except Exception:
        pass
    # tekrarları at, çok kısa adları eleme
    seen: list[str] = []
    for c in candidates:
        if len(c) >= 3 and c not in seen:
            seen.append(c)
    return closest(name, seen, threshold=threshold)


def _open_uwp(app_id: str) -> bool:
    """UWP/Mağaza uygulaması: shell:AppsFolder\\<AppID> ile aç (WindowsApps korumalı)."""
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f'Start-Process "shell:AppsFolder\\{app_id}"'],
            capture_output=True,
            timeout=20,
        )
        return True
    except Exception:
        return False


def open_app(name: str) -> tuple[bool, str]:
    target = resolve(name)
    if not target:
        return False, "Hangi uygulamayı açmamı istersin?"

    # 1) Taranmış listeden gelen WindowsApps (.exe korumalı) → UWP yolu
    if "\\WindowsApps\\" in target or "/WindowsApps/" in target:
        app_id = _uwp_app_id(name)
        if app_id and _open_uwp(app_id):
            return True, f"{name} açılıyor."
        return False, f"'{name}' bir Mağaza uygulaması; doğrudan açılamadı."

    try:
        # Kısayol (.lnk) → hedefini çözer
        if target.lower().endswith((".lnk", ".url")):
            os.startfile(target)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(
                [target],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "DETACHED_PROCESS", 0),
            )
        return True, f"{name} açılıyor."
    except PermissionError:
        app_id = _uwp_app_id(name)
        if app_id and _open_uwp(app_id):
            return True, f"{name} açılıyor."
        return False, f"'{name}' için erişim engellendi."
    except (FileNotFoundError, OSError):
        # PATH'te yok → Mağaza (UWP) uygulaması olabilir
        app_id = _uwp_app_id(name)
        if app_id and _open_uwp(app_id):
            return True, f"{name} açılıyor."
        return False, f"'{name}' adlı uygulamayı bulamadım."
    except Exception as exc:
        return False, f"'{name}' açılamadı: {exc}"


def _uwp_app_id(name: str) -> str | None:
    """PowerShell Get-StartApps ile UWP AppID bul (WhatsApp → ...!App)."""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
             "Get-StartApps | ForEach-Object { \"$($_.Name)|$($_.AppID)\" }"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25,
        )
        want = _normalize(name).replace("'", "").strip()
        want = _strip_turkish_suffix(want)
        for line in result.stdout.splitlines():
            if "|" not in line:
                continue
            app_name, app_id = line.split("|", 1)
            if _normalize(app_name).replace("'", "") == want and "!" in app_id:
                return app_id.strip()
    except Exception:
        pass
    return None


# Windows Mağaza uygulamaları farklı süreç adıyla çalışır:
# hesap makinesi → CalculatorApp.exe, fotoğraflar → PhotosApp.exe ...
UWP_PROCESS: dict[str, str] = {
    "calc": "CalculatorApp.exe",
    "calculatorapp": "CalculatorApp.exe",
    "hesap makinesi": "CalculatorApp.exe",
    "notepad": "notepad.exe",
    "photos": "PhotosApp.exe",
    "fotoğraflar": "PhotosApp.exe",
    "camera": "WindowsCamera.exe",
    "kamera": "WindowsCamera.exe",
    "clock": "ClockApp.exe",
    "saat": "ClockApp.exe",
    "store": "WinStore.App.exe",
    "mağaza": "WinStore.App.exe",
    "edge": "msedge.exe",
    "chrome": "chrome.exe",
}


def close_app(name: str) -> tuple[bool, str]:
    target = Path(resolve(name)).stem
    candidates = [f"{target}.exe"]
    alt = UWP_PROCESS.get((name or "").strip().lower()) or UWP_PROCESS.get(target.lower())
    if alt and alt not in candidates:
        candidates.append(alt)

    last = ""
    for exe in candidates:
        try:
            result = subprocess.run(
                ["taskkill", "/IM", exe, "/F"],
                capture_output=True,
                text=True,
                timeout=10,
            )
        except Exception as exc:
            last = f"'{name}' kapatılamadı: {exc}"
            continue
        if result.returncode == 0:
            return True, f"{name} kapatıldı."
        last = f"'{name}' çalışmıyor olabilir."
    return False, last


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


def installed_count() -> int:
    """Taranmış uygulama sayısı."""
    try:
        return len(app_scanner.ensure_scanned())
    except Exception:
        return 0
