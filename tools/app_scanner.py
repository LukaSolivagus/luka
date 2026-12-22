"""LUKA — sistem tarayıcısı.

İlk kurulumda (veya elle) bilgisayardaki uygulamaları tarar ve `data/apps.json`
dosyasına yazar. Böylece LUKA, kurulu her uygulamayı adıyla açabilir.

Taranan kaynaklar (Windows):
  1. Başlat Menüsü kısayolları (kullanıcı + tüm kullanıcılar)
  2. Kayıt defteri Uninstall anahtarları (Programlar ve Özellikler)
  3. Program Files / Program Files (x86) / AppData altındaki .exe dosyaları (sınırlı derinlik)
  4. PATH üzerindeki .exe / .cmd dosyaları
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from config import settings

SCAN_FILE = settings.DATA_DIR / "apps.json"

_SKIP_DIRS = {
    "windows", "winsxs", "system32", "syswow64", "microsoft.net", "node_modules",
    "temp", "tmp", "cache", "cache2", "logs", "log", "crashes", "installer",
    "$recycle.bin", "programdata", "packages", "webcache", "shadercache",
}
_SKIP_EXE = {
    "unins000.exe", "unins001.exe", "uninstall.exe", "setup.exe", "install.exe",
    "update.exe", "updater.exe", "crashpad_handler.exe", "crashreporter.exe",
    "vcredist_x64.exe", "vcredist_x86.exe", "python.exe", "pythonw.exe",
    "node.exe", "npm.exe", "npx.exe", "pip.exe", "git.exe", "git-bash.exe",
    "elevate.exe", "helper.exe", "service.exe", "launcher.exe", "report.exe",
}


@dataclass
class AppEntry:
    name: str        # görünen ad, küçük harf ("google chrome")
    path: str        # çalıştırılabilir dosya yolu
    source: str      # "start_menu" | "registry" | "program_files" | "path"


def _norm(name: str) -> str:
    return " ".join(name.strip().lower().replace(".exe", "").split())


# --- 1) Başlat Menüsü kısayolları -------------------------------------------
def _scan_start_menu() -> list[AppEntry]:
    entries: list[AppEntry] = []
    roots = [
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
    ]
    for root in roots:
        if not root.exists():
            continue
        for lnk in root.rglob("*.lnk"):
            name = _norm(lnk.stem)
            if not name or name.startswith("uninstall"):
                continue
            entries.append(AppEntry(name, str(lnk), "start_menu"))
    return entries


# --- 2) Kayıt defteri: Programlar ve Özellikler ------------------------------
def _scan_registry() -> list[AppEntry]:
    if sys.platform != "win32":
        return []
    entries: list[AppEntry] = []
    try:
        import winreg

        keys = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        ]
        for hive, sub in keys:
            try:
                with winreg.OpenKey(hive, sub) as root:
                    for i in range(winreg.QueryInfoKey(root)[0]):
                        try:
                            with winreg.OpenKey(root, winreg.EnumKey(root, i)) as k:
                                def val(n):
                                    try:
                                        return winreg.QueryValueEx(k, n)[0]
                                    except Exception:
                                        return None

                                name = val("DisplayName")
                                icon = val("DisplayIcon")
                                if not name:
                                    continue
                                path = ""
                                if icon:
                                    path = icon.split(",")[0].strip('"').strip()
                                    if path and not path.lower().endswith(".exe"):
                                        path = ""
                                entries.append(AppEntry(_norm(name), path, "registry"))
                        except Exception:
                            continue
            except Exception:
                continue
    except Exception:
        pass
    return entries


# --- 3) Program Files altındaki .exe'ler -------------------------------------
def _scan_program_files(max_depth: int = 4) -> list[AppEntry]:
    entries: list[AppEntry] = []
    roots = [Path(os.environ.get("PROGRAMFILES", "")),
             Path(os.environ.get("PROGRAMFILES(X86)", "")),
             Path(os.environ.get("LOCALAPPDATA", "")) / "Programs"]
    for root in roots:
        if not root or not root.exists():
            continue
        root_depth = len(root.parts)
        for dirpath, dirnames, filenames in os.walk(root):
            depth = len(Path(dirpath).parts) - root_depth
            if depth >= max_depth:
                dirnames[:] = []
            dirnames[:] = [d for d in dirnames if d.lower() not in _SKIP_DIRS]
            for fn in filenames:
                low = fn.lower()
                if not low.endswith(".exe") or low in _SKIP_EXE:
                    continue
                if low.startswith("unins") or "installer" in low or "setup" in low:
                    continue
                entries.append(AppEntry(_norm(Path(fn).stem), str(Path(dirpath) / fn), "program_files"))
    return entries


# --- 4) PATH ----------------------------------------------------------------
def _scan_path() -> list[AppEntry]:
    entries: list[AppEntry] = []
    seen: set[str] = set()
    for d in os.environ.get("PATH", "").split(os.pathsep):
        try:
            p = Path(d)
            if not p.is_dir():
                continue
            for fn in p.iterdir():
                if fn.suffix.lower() not in (".exe", ".cmd", ".bat"):
                    continue
                low = fn.name.lower()
                if low in _SKIP_EXE or low.startswith("unins"):
                    continue
                if fn.stem in seen:
                    continue
                seen.add(fn.stem)
                entries.append(AppEntry(_norm(fn.stem), str(fn), "path"))
        except Exception:
            continue
    return entries


# --- toplama ----------------------------------------------------------------
def scan(save: bool = True) -> dict[str, str]:
    """Tüm kaynakları tara, ada göre tekilleştir, dosyaya yaz.

    Dönüş: {ad: yol} — ilk (en güvenilir) kaynak kazanır.
    """
    priority = {"start_menu": 0, "registry": 1, "path": 2, "program_files": 3}
    found: dict[str, AppEntry] = {}

    for entry in (_scan_start_menu() + _scan_registry() + _scan_path() + _scan_program_files()):
        if not entry.name:
            continue
        current = found.get(entry.name)
        if current is None or priority[entry.source] < priority[current.source]:
            found[entry.name] = entry
        # aynı adın farklı yazımları ("google chrome" / "chrome") ayrı kalır

    result = {name: e.path for name, e in sorted(found.items())}
    if save:
        SCAN_FILE.parent.mkdir(parents=True, exist_ok=True)
        SCAN_FILE.write_text(
            json.dumps([asdict(e) for e in found.values()], ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
    return result


def load() -> dict[str, str]:
    """Daha önce taranmış listeyi oku. Yoksa boş sözlük."""
    if not SCAN_FILE.exists():
        return {}
    try:
        data = json.loads(SCAN_FILE.read_text(encoding="utf-8"))
        return {e["name"]: e["path"] for e in data if e.get("path")}
    except Exception:
        return {}


def ensure_scanned() -> dict[str, str]:
    """İlk kurulumda tarama yoksa tarar."""
    apps = load()
    if apps:
        return apps
    return scan()
