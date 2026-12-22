"""LUKA — sistem kontrolü.

Sistem bilgisi okur, ses seviyesi/kilit/uyku/kapatma gibi işlemleri yapar.
Tehlikeli işlemler izin kapısından (CONFIRM) geçmeden çalışmaz.
"""
from __future__ import annotations

import os
import subprocess
from typing import Any


def info() -> dict[str, Any]:
    """CPU, RAM, disk ve pil bilgisi. psutil yoksa temel bilgi."""
    data: dict[str, Any] = {"os": os.name, "cpu_percent": None, "memory_percent": None,
                            "disk_percent": None, "battery_percent": None}
    try:
        import psutil

        data["cpu_percent"] = psutil.cpu_percent(interval=0.2)
        data["memory_percent"] = psutil.virtual_memory().percent
        data["disk_percent"] = psutil.disk_usage(os.path.abspath(os.sep)).percent
        bat = psutil.sensors_battery()
        data["battery_percent"] = None if bat is None else round(bat.percent)
    except Exception:
        pass
    return data


def info_text() -> str:
    d = info()
    parts = []
    if d["cpu_percent"] is not None:
        parts.append(f"CPU %{d['cpu_percent']}")
    if d["memory_percent"] is not None:
        parts.append(f"RAM %{d['memory_percent']}")
    if d["disk_percent"] is not None:
        parts.append(f"Disk %{d['disk_percent']}")
    if d["battery_percent"] is not None:
        parts.append(f"Pil %{d['battery_percent']}")
    return " | ".join(parts) if parts else "Sistem bilgisi okunamadı."


def set_volume(level: int) -> tuple[bool, str]:
    """Windows'ta ses seviyesini ayarla (0-100)."""
    level = max(0, min(100, int(level)))
    try:
        import ctypes

        # Windows ses arayüzü: pycaw yoksa yalnızca tuş simülasyonu
        return False, "Ses seviyesi ayarı için 'pycaw' paketi gerekiyor."
    except Exception as exc:
        return False, f"Ses ayarlanamadı: {exc}"


def lock() -> tuple[bool, str]:
    try:
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], timeout=5)
        return True, "Ekran kilitlendi."
    except Exception as exc:
        return False, f"Kilitlenemedi: {exc}"


def sleep() -> tuple[bool, str]:
    try:
        subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], timeout=5)
        return True, "Bilgisayar uykuya alınıyor."
    except Exception as exc:
        return False, f"Uyku moduna alınamadı: {exc}"


def shutdown(restart: bool = False) -> tuple[bool, str]:
    args = ["shutdown", "/r", "/t", "0"] if restart else ["shutdown", "/s", "/t", "0"]
    try:
        subprocess.run(args, timeout=5)
        return True, "Yeniden başlatılıyor." if restart else "Bilgisayar kapanıyor."
    except Exception as exc:
        return False, f"Kapatma başarısız: {exc}"
