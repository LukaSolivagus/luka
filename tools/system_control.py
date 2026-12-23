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
    """Windows'ta ses seviyesini ayarla (0-100).

    Ek paket gerekmez: PowerShell ile ses tuşları simüle edilir
    (sessize al → aç → sonuna kadar kıs → hedefe kadar yükselt).
    """
    level = max(0, min(100, int(level)))
    up = int(round(level / 2))  # her tuş basışı ~%2

    script = f"""
$ErrorActionPreference='Stop'
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class LukaVol {{
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
  public static void Press(byte vk, int times) {{
    for (int i = 0; i < times; i++) {{
      keybd_event(vk, 0, 0, UIntPtr.Zero);
      keybd_event(vk, 0, 2, UIntPtr.Zero);
      System.Threading.Thread.Sleep(12);
    }}
  }}
}}
"@
[LukaVol]::Press(0xAD, 1)
Start-Sleep -Milliseconds 50
[LukaVol]::Press(0xAD, 1)
[LukaVol]::Press(0xAE, 55)
[LukaVol]::Press(0xAF, {up})
Write-Output "ok"
"""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True, text=True, timeout=60,
        )
    except Exception as exc:
        return False, f"Ses ayarlanamadı: {exc}"
    if result.returncode == 0 and "ok" in (result.stdout or "").lower():
        return True, f"Ses seviyesi %{level} yapıldı."
    return False, "Ses seviyesi ayarlanamadı efendim."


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
