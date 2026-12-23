"""LUKA — hafıza yedekleme ve geri yükleme (Faz 5.3 / 5.7).

`data/luka.db` veritabanını zaman damgalı bir dosyaya kopyalar,
geri yükleme yapar ve eski yedekleri listeler.
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config import settings

BACKUP_DIR = settings.DATA_DIR / "backups"


@dataclass
class BackupInfo:
    path: Path
    created_at: str
    size_bytes: int

    @property
    def name(self) -> str:
        return self.path.name


def _stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def backup_database(source: Path | None = None, keep: int = 20) -> BackupInfo | None:
    """Veritabanını yedekle. Kaynak yoksa None."""
    src = Path(source) if source else Path(settings.DATABASE_PATH)
    if not src.exists():
        return None
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    target = BACKUP_DIR / f"luka-{_stamp()}.db"
    try:
        shutil.copy2(src, target)
    except Exception:
        return None

    # eski yedekleri temizle (en yeni `keep` tanesi kalır)
    backups = sorted(BACKUP_DIR.glob("luka-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in backups[keep:]:
        try:
            old.unlink()
        except Exception:
            pass

    return BackupInfo(target, _stamp(), target.stat().st_size)


def list_backups() -> list[BackupInfo]:
    if not BACKUP_DIR.exists():
        return []
    out: list[BackupInfo] = []
    for p in sorted(BACKUP_DIR.glob("luka-*.db"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            out.append(BackupInfo(p, datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
                                  p.stat().st_size))
        except Exception:
            continue
    return out


def restore_database(backup: Path | str, target: Path | None = None) -> bool:
    """Yedeği geri yükle. Geri yüklemeden önce mevcut veritabanı da yedeklenir."""
    src = Path(backup)
    if not src.exists():
        return False
    dst = Path(target) if target else Path(settings.DATABASE_PATH)
    try:
        if dst.exists():
            backup_database(dst, keep=20)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return True
    except Exception:
        return False


def latest() -> BackupInfo | None:
    items = list_backups()
    return items[0] if items else None
