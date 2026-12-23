"""LUKA — API anahtarı kasası (Faz 5.3).

Anahtarlar `.env` dosyasında düz metin durmaz. Bu modül onları Windows'un
kullanıcıya özel şifreleme katmanıyla (DPAPI) şifreleyip `data/secrets.dat`
dosyasına yazar. Dosya başka bir kullanıcı/makinede açılamaz.

DPAPI yoksa (ör. Linux) kayıt yine yapılır ama `encrypted=False` işaretlenir.
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from config import settings

SECRETS_FILE = settings.DATA_DIR / "secrets.dat"


# --- DPAPI (Windows) ---------------------------------------------------------
def _dpapi(text: str, protect: bool = True) -> str | None:
    """Windows DPAPI ile şifrele/çöz. Başarısızsa None."""
    if os.name != "nt":
        return None
    mode = "Protect" if protect else "Unprotect"
    script = (
        "Add-Type -AssemblyName System.Security;"
        "$b=[Convert]::FromBase64String('%s');"
        "$r=[System.Security.Cryptography.ProtectedData]::%s("
        "$b,$null,[System.Security.Cryptography.DataProtectionScope]::CurrentUser);"
        "[Convert]::ToBase64String($r)" % (text, mode)
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, text=True, timeout=30,
        )
    except Exception:
        return None
    out = (result.stdout or "").strip()
    if result.returncode != 0 or not out:
        return None
    return out


class SecretStore:
    """Şifreli anahtar deposu."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else SECRETS_FILE
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, dict[str, Any]] | None = None

    # --- iç yükleme ----------------------------------------------------------
    def _load(self) -> dict[str, dict[str, Any]]:
        if self._data is not None:
            return self._data
        if not self.path.exists():
            self._data = {}
            return self._data
        try:
            self._data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            self._data = {}
        return self._data

    def _save(self) -> None:
        try:
            self.path.write_text(
                json.dumps(self._data or {}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            try:
                os.chmod(self.path, 0o600)
            except Exception:
                pass
        except Exception:
            pass

    # --- genel API -----------------------------------------------------------
    def set(self, name: str, value: str) -> bool:
        """Anahtarı şifreleyip sakla."""
        name = (name or "").strip().upper()
        if not name or not value:
            return False
        data = self._load()
        encoded = base64.b64encode(value.encode("utf-8")).decode("ascii")
        protected = _dpapi(encoded, protect=True)
        data[name] = {
            "value": protected or encoded,
            "encrypted": protected is not None,
        }
        self._data = data
        self._save()
        return True

    def get(self, name: str) -> str | None:
        """Anahtarı çözüp döndür."""
        name = (name or "").strip().upper()
        entry = self._load().get(name)
        if not entry:
            # .env yedeği: kasa boşsa ortam değişkenine bak
            env = os.getenv(name) or os.getenv(f"LUKA_{name}")
            return env or None
        raw = entry.get("value", "")
        if entry.get("encrypted"):
            plain = _dpapi(raw, protect=False)
            if plain is None:
                return None
            try:
                return base64.b64decode(plain).decode("utf-8")
            except Exception:
                return None
        try:
            return base64.b64decode(raw).decode("utf-8")
        except Exception:
            return None

    def delete(self, name: str) -> bool:
        data = self._load()
        if name.upper() in data:
            del data[name.upper()]
            self._save()
            return True
        return False

    def names(self) -> list[str]:
        """Kayıtlı anahtar adları (değerleri asla döndürülmez)."""
        return sorted(self._load().keys())

    def masked(self, name: str) -> str:
        """Gösterim için: 'sk-1…9f' gibi."""
        value = self.get(name)
        if not value:
            return "(tanımsız)"
        if len(value) <= 8:
            return value[:2] + "…"
        return f"{value[:4]}…{value[-2:]}"


# Uygulama genelinde tek kasa
secrets = SecretStore()
