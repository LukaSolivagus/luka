"""LUKA — program yönetimi ve sistem takibi (Faz 5.1).

Çalışan programları listeler, sonlandırır, sistem durumunu izler ve
işlem sonuçlarını raporlanabilir bir sözlüğe çevirir.
"""
from __future__ import annotations

import platform
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class ProcessInfo:
    name: str
    pid: int
    memory_mb: float
    cpu_percent: float


@dataclass
class SystemSnapshot:
    time: str
    cpu_percent: float
    ram_percent: float
    disk_percent: float
    battery_percent: float | None
    processes: int
    top: list[ProcessInfo] = field(default_factory=list)


def _psutil():
    try:
        import psutil  # type: ignore

        return psutil
    except Exception:
        return None


def list_processes(limit: int = 15) -> list[ProcessInfo]:
    """Bellek kullanımına göre en büyük süreçler."""
    psutil = _psutil()
    if psutil is None:
        return []
    out: list[ProcessInfo] = []
    for proc in psutil.process_iter(["name", "memory_info"]):
        try:
            info = proc.info
            name = info.get("name") or ""
            mem = getattr(info.get("memory_info"), "rss", 0) or 0
            out.append(ProcessInfo(name, proc.pid, round(mem / 1024 / 1024, 1), 0.0))
        except Exception:
            continue
    out.sort(key=lambda p: p.memory_mb, reverse=True)
    return out[:limit]


def kill_process(name: str) -> tuple[bool, str]:
    """Adı verilen süreci sonlandır (önce kibarca, sonra zorla)."""
    psutil = _psutil()
    if psutil is None:
        return False, "psutil paketi yok efendim."
    target = (name or "").strip().lower()
    if not target:
        return False, "Hangi programı kapatmamı istersiniz efendim?"
    killed = 0
    for proc in psutil.process_iter(["name"]):
        try:
            pname = (proc.info.get("name") or "").lower()
            if pname == target or pname == f"{target}.exe" or pname.startswith(target):
                proc.terminate()
                killed += 1
        except Exception:
            continue
    if killed:
        return True, f"{name} kapatıldı efendim."
    return False, f"'{name}' çalışan bir program olarak bulunamadı efendim."


def snapshot(top: int = 5) -> SystemSnapshot:
    """Anlık sistem durumu."""
    psutil = _psutil()
    now = datetime.now().isoformat(timespec="seconds")
    if psutil is None:
        return SystemSnapshot(now, 0.0, 0.0, 0.0, None, 0, [])
    try:
        cpu = psutil.cpu_percent(interval=0.2)
    except Exception:
        cpu = 0.0
    try:
        ram = psutil.virtual_memory().percent
    except Exception:
        ram = 0.0
    try:
        disk = psutil.disk_usage("C:/").percent
    except Exception:
        disk = 0.0
    battery = None
    try:
        bat = psutil.sensors_battery()
        battery = round(bat.percent, 0) if bat else None
    except Exception:
        battery = None
    try:
        count = len(psutil.pids())
    except Exception:
        count = 0
    return SystemSnapshot(now, round(cpu, 1), round(ram, 1), round(disk, 1),
                          battery, count, list_processes(top))


def track(seconds: int = 5, interval: float = 1.0) -> dict[str, Any]:
    """Belirtilen süre boyunca sistem durumunu izle, özet döndür."""
    samples: list[SystemSnapshot] = []
    end = time.time() + max(1, seconds)
    while time.time() < end:
        samples.append(snapshot(top=1))
        time.sleep(max(0.2, interval))
    if not samples:
        return {"ok": False, "message": "İzleme yapılamadı efendim."}
    cpus = [s.cpu_percent for s in samples]
    rams = [s.ram_percent for s in samples]
    return {
        "ok": True,
        "samples": len(samples),
        "cpu_avg": round(sum(cpus) / len(cpus), 1),
        "cpu_max": max(cpus),
        "ram_avg": round(sum(rams) / len(rams), 1),
        "ram_max": max(rams),
        "message": (f"{len(samples)} örnek aldım efendim. "
                    f"CPU ort. %{round(sum(cpus) / len(cpus), 1)} (en yüksek %{max(cpus)}), "
                    f"RAM ort. %{round(sum(rams) / len(rams), 1)} (en yüksek %{max(rams)})."),
    }


def report(snap: SystemSnapshot) -> str:
    """Sistem anlık görüntüsünü tek satırlık rapora çevir."""
    bat = f" | Pil %{int(snap.battery_percent)}" if snap.battery_percent is not None else ""
    return (f"CPU %{snap.cpu_percent} | RAM %{snap.ram_percent} | "
            f"Disk %{snap.disk_percent}{bat} | {snap.processes} süreç")


def platform_info() -> dict[str, str]:
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "python": platform.python_version(),
    }
