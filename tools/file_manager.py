"""LUKA — dosya ve klasör işlemleri (Faz 5.1).

Tüm işlemler `security.file_access` sınırından geçer: LUKA yalnızca
izin verilen alanlarda çalışır. Her işlem sonucu (ok, mesaj, veri) döner
ve çağıran taraf bunu raporlar.
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from security import file_access

TEXT_EXT = {".txt", ".md", ".py", ".json", ".csv", ".log", ".ini", ".yaml", ".yml",
            ".html", ".css", ".js", ".xml", ".rst", ".doc", ".docx"}


@dataclass
class FileResult:
    ok: bool
    message: str
    data: object = None


def _guard(path: str | Path) -> Path | None:
    try:
        return file_access.require(path)
    except file_access.AccessDenied as exc:
        return None
    except Exception:
        return None


def list_dir(path: str, limit: int = 50) -> FileResult:
    target = _guard(path)
    if target is None:
        return FileResult(False, f"'{path}' klasörüne erişim iznim yok efendim.")
    if not target.exists():
        return FileResult(False, f"'{path}' klasörü bulunamadı efendim.")
    if not target.is_dir():
        return FileResult(False, f"'{path}' bir klasör değil efendim.")
    try:
        items = sorted(target.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
    except Exception as exc:
        return FileResult(False, f"Klasör okunamadı: {exc}")
    names = []
    for item in items[:limit]:
        names.append(item.name + ("/" if item.is_dir() else ""))
    return FileResult(True, f"{target.name} klasöründe {len(items)} öğe var efendim.", names)


def read_text(path: str, max_chars: int = 4000) -> FileResult:
    target = _guard(path)
    if target is None:
        return FileResult(False, f"'{path}' dosyasına erişim iznim yok efendim.")
    if not target.exists() or not target.is_file():
        return FileResult(False, f"'{path}' dosyası bulunamadı efendim.")
    try:
        text = target.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return FileResult(False, f"Dosya okunamadı: {exc}")
    truncated = len(text) > max_chars
    return FileResult(True, text[:max_chars], {"truncated": truncated, "size": len(text)})


def write_text(path: str, content: str, append: bool = False) -> FileResult:
    target = _guard(path)
    if target is None:
        return FileResult(False, f"'{path}' dosyasına yazma iznim yok efendim.")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append else "w"
        with target.open(mode, encoding="utf-8") as fh:
            fh.write(content)
    except Exception as exc:
        return FileResult(False, f"Yazılamadı: {exc}")
    return FileResult(True, f"{target.name} dosyasına yazdım efendim.")


def make_folder(path: str) -> FileResult:
    target = _guard(path)
    if target is None:
        return FileResult(False, f"'{path}' için iznim yok efendim.")
    try:
        target.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        return FileResult(False, f"Klasör oluşturulamadı: {exc}")
    return FileResult(True, f"{target.name} klasörünü oluşturdum efendim.")


def copy_item(src: str, dst: str) -> FileResult:
    s = _guard(src)
    d = _guard(dst)
    if s is None or d is None:
        return FileResult(False, "Kopyalama için iznim yok efendim.")
    if not s.exists():
        return FileResult(False, f"'{src}' bulunamadı efendim.")
    try:
        if s.is_dir():
            shutil.copytree(s, d, dirs_exist_ok=True)
        else:
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d)
    except Exception as exc:
        return FileResult(False, f"Kopyalanamadı: {exc}")
    return FileResult(True, f"{s.name} kopyalandı efendim.")


def move_item(src: str, dst: str) -> FileResult:
    s = _guard(src)
    d = _guard(dst)
    if s is None or d is None:
        return FileResult(False, "Taşıma için iznim yok efendim.")
    if not s.exists():
        return FileResult(False, f"'{src}' bulunamadı efendim.")
    try:
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(s), str(d))
    except Exception as exc:
        return FileResult(False, f"Taşınamadı: {exc}")
    return FileResult(True, f"{s.name} taşındı efendim.")


def search_files(folder: str, pattern: str = "*", limit: int = 30) -> FileResult:
    """Klasör içinde adı desene uyan dosyaları bul (özyinelemeli)."""
    target = _guard(folder)
    if target is None:
        return FileResult(False, f"'{folder}' klasörüne erişim iznim yok efendim.")
    if not target.exists():
        return FileResult(False, f"'{folder}' klasörü bulunamadı efendim.")
    try:
        found = [str(p) for p in target.rglob(pattern) if p.is_file()]
    except Exception as exc:
        return FileResult(False, f"Arama yapılamadı: {exc}")
    return FileResult(True, f"{len(found)} dosya buldum efendim.", found[:limit])


def folder_summary(folder: str) -> FileResult:
    """Klasördeki metin dosyalarının kısa özeti (okunacak dosya listesi)."""
    target = _guard(folder)
    if target is None:
        return FileResult(False, f"'{folder}' klasörüne erişim iznim yok efendim.")
    if not target.exists() or not target.is_dir():
        return FileResult(False, f"'{folder}' klasörü bulunamadı efendim.")
    files = []
    try:
        for p in sorted(target.rglob("*")):
            if p.is_file() and p.suffix.lower() in TEXT_EXT:
                files.append(p)
    except Exception as exc:
        return FileResult(False, f"Klasör okunamadı: {exc}")
    return FileResult(True, f"{len(files)} metin dosyası var efendim.", [str(f) for f in files])
