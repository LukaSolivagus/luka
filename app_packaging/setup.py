"""LUKA — Windows kurulum ve paketleme (Faz 5.7).

Kullanım:
    python packaging/setup.py build        → dist/Luka/ (çalıştırılabilir klasör)
    python packaging/setup.py installer    → dist/LukaKurulum.exe (Inno Setup varsa)
    python packaging/setup.py autostart    → Windows başlangıcına ekle
    python packaging/setup.py autostart-off → başlangıçtan kaldır
    python packaging/setup.py version      → sürüm bilgisi
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_NAME = "Luka"
VERSION = "1.0.0"
ENTRY = ROOT / "main.py"

STARTUP_SCRIPT = """@echo off
cd /d "{root}"
start "" "{python}" "{entry}" --gui
"""


def build() -> int:
    """PyInstaller ile çalıştırılabilir klasör üret."""
    try:
        import PyInstaller  # type: ignore  # noqa: F401
    except Exception:
        print("PyInstaller kurulu değil. Kurulum: pip install pyinstaller")
        return 1
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--windowed", "--name", APP_NAME,
        "--add-data", f"{ROOT / 'data'}{os.pathsep}data",
        "--hidden-import", "PySide6.QtWidgets",
        str(ENTRY),
    ]
    print("Çalıştırılıyor:", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(ROOT))


def installer() -> int:
    """Inno Setup ile kurulum dosyası üret (varsa)."""
    iss = ROOT / "app_packaging" / "luka.iss"
    iscc = shutil.which("iscc")
    if not iscc:
        # Inno Setup kullanıcı klasörüne kurulmuş olabilir
        candidate = (Path.home() / "AppData" / "Local" / "Programs"
                     / "Inno Setup 6" / "ISCC.exe")
        if candidate.exists():
            iscc = str(candidate)
    if not iscc:
        print("Inno Setup (iscc) bulunamadı. https://jrsoftware.org/isdl.php adresinden kurabilirsiniz.")
        return 1
    return subprocess.call([iscc, str(iss)], cwd=str(ROOT))


def autostart(enable: bool = True) -> int:
    """Windows başlangıç klasörüne komut dosyası ekle veya kaldır."""
    startup = Path(os.getenv("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    if not startup.exists():
        print("Başlangıç klasörü bulunamadı:", startup)
        return 1
    target = startup / "Luka.bat"
    if enable:
        target.write_text(
            STARTUP_SCRIPT.format(root=ROOT, python=sys.executable, entry=ENTRY),
            encoding="utf-8",
        )
        print("Başlangıca eklendi:", target)
    else:
        if target.exists():
            target.unlink()
            print("Başlangıçtan kaldırıldı:", target)
        else:
            print("Başlangıç kaydı yok.")
    return 0


def version() -> int:
    print(f"{APP_NAME} {VERSION}")
    print(f"Kök: {ROOT}")
    return 0


def main() -> int:
    action = sys.argv[1] if len(sys.argv) > 1 else "version"
    if action == "build":
        return build()
    if action == "installer":
        return installer()
    if action == "autostart":
        return autostart(True)
    if action == "autostart-off":
        return autostart(False)
    return version()


if __name__ == "__main__":
    raise SystemExit(main())
