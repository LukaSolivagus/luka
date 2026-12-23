"""LUKA — bulut depolama (Faz 5.2).

Google Drive, Dropbox ve OneDrive (Microsoft Graph) için gerçek bağlantı
katmanı. Anahtarlar `security.secret_store` (DPAPI) kasasından okunur.

Kullanım:
    cloud.durum()                 → hangi servis bağlı
    cloud.yukle("rapor.txt")      → dosyayı buluta yükler (onay ister)
    cloud.listele()               → buluttaki dosyalar
    cloud.indir("uzak/rapor.txt") → buluttan indirir

Anahtar yoksa tüm çağrılar anlamlı bir "bağlı değil" mesajı döndürür;
yerel dosya servisi (`integrations.files_service`) çalışmaya devam eder.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from integrations.base import Service
from security.secret_store import secrets


@dataclass
class CloudResult:
    ok: bool
    message: str
    data: object | None = None


# --- servis tanımları --------------------------------------------------------
class CloudProvider(Service):
    """Tek bir bulut sağlayıcısı."""

    name = "bulut"
    secret_name = ""
    env_name = ""

    def token(self) -> str | None:
        return self.key()

    def listele(self, limit: int = 20) -> CloudResult:
        raise NotImplementedError

    def yukle(self, local_path: str, uzak: str | None = None) -> CloudResult:
        raise NotImplementedError

    def indir(self, uzak: str, hedef: str | None = None) -> CloudResult:
        raise NotImplementedError


class GoogleDrive(CloudProvider):
    """Google Drive REST API (v3) — erişim jetonu veya API anahtarı."""

    name = "Google Drive"
    secret_name = "GOOGLE_DRIVE_KEY"
    env_name = "GOOGLE_DRIVE_KEY"
    api = "https://www.googleapis.com/drive/v3"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token()}"}

    def listele(self, limit: int = 20) -> CloudResult:
        if not self.token():
            return CloudResult(False, "Google Drive bağlı değil efendim: GOOGLE_DRIVE_KEY tanımlı değil.")
        try:
            import httpx

            r = httpx.get(f"{self.api}/files", headers=self._headers(),
                          params={"pageSize": limit, "fields": "files(id,name,mimeType,size)"},
                          timeout=15)
            if r.status_code == 401:
                return CloudResult(False, "Google Drive jetonu geçersiz efendim.")
            r.raise_for_status()
            files = r.json().get("files", [])
            return CloudResult(True, f"Google Drive'da {len(files)} dosya buldum efendim.", files)
        except Exception as exc:
            return CloudResult(False, f"Google Drive'a ulaşamadım efendim: {exc}")

    def yukle(self, local_path: str, uzak: str | None = None) -> CloudResult:
        if not self.token():
            return CloudResult(False, "Google Drive bağlı değil efendim.")
        path = Path(local_path)
        if not path.exists():
            return CloudResult(False, f"Dosya bulunamadı: {path}")
        try:
            import httpx

            meta = {"name": uzak or path.name}
            r = httpx.post(
                "https://www.googleapis.com/upload/drive/v3/files",
                headers=self._headers(),
                params={"uploadType": "multipart"},
                files={
                    "metadata": (None, str(meta).replace("'", '"'), "application/json"),
                    "file": (path.name, path.read_bytes()),
                },
                timeout=60,
            )
            if r.status_code in (401, 403):
                return CloudResult(False, "Google Drive yükleme izni yok efendim (jeton kapsamı).")
            r.raise_for_status()
            return CloudResult(True, f"{path.name} Google Drive'a yüklendi efendim.", r.json())
        except Exception as exc:
            return CloudResult(False, f"Yükleme başarısız efendim: {exc}")

    def indir(self, uzak: str, hedef: str | None = None) -> CloudResult:
        if not self.token():
            return CloudResult(False, "Google Drive bağlı değil efendim.")
        try:
            import httpx

            r = httpx.get(f"{self.api}/files/{uzak}", headers=self._headers(),
                          params={"alt": "media"}, timeout=60)
            r.raise_for_status()
            target = Path(hedef or Path(uzak).name)
            target.write_bytes(r.content)
            return CloudResult(True, f"{target.name} indirildi efendim.", str(target))
        except Exception as exc:
            return CloudResult(False, f"İndirme başarısız efendim: {exc}")


class Dropbox(CloudProvider):
    """Dropbox API v2."""

    name = "Dropbox"
    secret_name = "DROPBOX_KEY"
    env_name = "DROPBOX_KEY"
    api = "https://api.dropboxapi.com/2"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token()}", "Content-Type": "application/json"}

    def listele(self, limit: int = 20) -> CloudResult:
        if not self.token():
            return CloudResult(False, "Dropbox bağlı değil efendim: DROPBOX_KEY tanımlı değil.")
        try:
            import httpx

            r = httpx.post(f"{self.api}/files/list_folder", headers=self._headers(),
                           json={"path": "", "limit": limit}, timeout=15)
            if r.status_code == 401:
                return CloudResult(False, "Dropbox jetonu geçersiz efendim.")
            r.raise_for_status()
            entries = r.json().get("entries", [])
            return CloudResult(True, f"Dropbox'ta {len(entries)} öğe var efendim.", entries)
        except Exception as exc:
            return CloudResult(False, f"Dropbox'a ulaşamadım efendim: {exc}")

    def yukle(self, local_path: str, uzak: str | None = None) -> CloudResult:
        if not self.token():
            return CloudResult(False, "Dropbox bağlı değil efendim.")
        path = Path(local_path)
        if not path.exists():
            return CloudResult(False, f"Dosya bulunamadı: {path}")
        try:
            import httpx

            target = uzak or f"/{path.name}"
            r = httpx.post(
                "https://content.dropboxapi.com/2/files/upload",
                headers={
                    "Authorization": f"Bearer {self.token()}",
                    "Dropbox-API-Arg": f'{{"path": "{target}", "mode": "overwrite"}}',
                    "Content-Type": "application/octet-stream",
                },
                content=path.read_bytes(), timeout=60,
            )
            if r.status_code == 401:
                return CloudResult(False, "Dropbox yükleme izni yok efendim.")
            r.raise_for_status()
            return CloudResult(True, f"{path.name} Dropbox'a yüklendi efendim.", r.json())
        except Exception as exc:
            return CloudResult(False, f"Yükleme başarısız efendim: {exc}")

    def indir(self, uzak: str, hedef: str | None = None) -> CloudResult:
        if not self.token():
            return CloudResult(False, "Dropbox bağlı değil efendim.")
        try:
            import httpx

            r = httpx.post(
                "https://content.dropboxapi.com/2/files/download",
                headers={
                    "Authorization": f"Bearer {self.token()}",
                    "Dropbox-API-Arg": f'{{"path": "{uzak}"}}',
                },
                timeout=60,
            )
            r.raise_for_status()
            target = Path(hedef or Path(uzak).name)
            target.write_bytes(r.content)
            return CloudResult(True, f"{target.name} indirildi efendim.", str(target))
        except Exception as exc:
            return CloudResult(False, f"İndirme başarısız efendim: {exc}")


class OneDrive(CloudProvider):
    """Microsoft Graph (OneDrive) — erişim jetonu ile."""

    name = "OneDrive"
    secret_name = "ONEDRIVE_KEY"
    env_name = "ONEDRIVE_KEY"
    api = "https://graph.microsoft.com/v1.0/me/drive"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token()}"}

    def listele(self, limit: int = 20) -> CloudResult:
        if not self.token():
            return CloudResult(False, "OneDrive bağlı değil efendim: ONEDRIVE_KEY tanımlı değil.")
        try:
            import httpx

            r = httpx.get(f"{self.api}/root/children", headers=self._headers(),
                          params={"$top": limit}, timeout=15)
            if r.status_code == 401:
                return CloudResult(False, "OneDrive jetonu geçersiz efendim.")
            r.raise_for_status()
            items = r.json().get("value", [])
            return CloudResult(True, f"OneDrive'da {len(items)} öğe var efendim.", items)
        except Exception as exc:
            return CloudResult(False, f"OneDrive'a ulaşamadım efendim: {exc}")

    def yukle(self, local_path: str, uzak: str | None = None) -> CloudResult:
        if not self.token():
            return CloudResult(False, "OneDrive bağlı değil efendim.")
        path = Path(local_path)
        if not path.exists():
            return CloudResult(False, f"Dosya bulunamadı: {path}")
        try:
            import httpx

            target = uzak or path.name
            r = httpx.put(f"{self.api}/root:/{target}:/content", headers=self._headers(),
                          content=path.read_bytes(), timeout=60)
            if r.status_code in (401, 403):
                return CloudResult(False, "OneDrive yükleme izni yok efendim.")
            r.raise_for_status()
            return CloudResult(True, f"{path.name} OneDrive'a yüklendi efendim.", r.json())
        except Exception as exc:
            return CloudResult(False, f"Yükleme başarısız efendim: {exc}")

    def indir(self, uzak: str, hedef: str | None = None) -> CloudResult:
        if not self.token():
            return CloudResult(False, "OneDrive bağlı değil efendim.")
        try:
            import httpx

            r = httpx.get(f"{self.api}/root:/{uzak}:/content", headers=self._headers(), timeout=60)
            r.raise_for_status()
            target = Path(hedef or Path(uzak).name)
            target.write_bytes(r.content)
            return CloudResult(True, f"{target.name} indirildi efendim.", str(target))
        except Exception as exc:
            return CloudResult(False, f"İndirme başarısız efendim: {exc}")


# --- toplayıcı ---------------------------------------------------------------
class CloudStorage:
    """Bağlı bulut servislerini tek yerden yönetir."""

    providers = (GoogleDrive(), Dropbox(), OneDrive())

    def status(self) -> str:
        lines = []
        for p in self.providers:
            ok = p.configured()
            lines.append(f"• {p.name}: {'bağlı' if ok else 'bağlı değil'}")
        return "Bulut depolama durumu:\n" + "\n".join(lines)

    def connected(self) -> list[CloudProvider]:
        return [p for p in self.providers if p.token()]

    def listele(self, limit: int = 20) -> CloudResult:
        for p in self.connected():
            result = p.listele(limit)
            if result.ok:
                return result
        return CloudResult(False, "Bağlı bir bulut servisi yok efendim. "
                                  "Anahtar tanımlamak için: LUKA 'bulut anahtarı ekle'")

    def yukle(self, local_path: str, uzak: str | None = None) -> CloudResult:
        for p in self.connected():
            result = p.yukle(local_path, uzak)
            if result.ok:
                return result
        return CloudResult(False, "Bağlı bir bulut servisi yok efendim.")

    def indir(self, uzak: str, hedef: str | None = None) -> CloudResult:
        for p in self.connected():
            result = p.indir(uzak, hedef)
            if result.ok:
                return result
        return CloudResult(False, "Bağlı bir bulut servisi yok efendim.")

    def set_key(self, provider: str, token: str) -> tuple[bool, str]:
        """Anahtarı şifreli kasaya yaz."""
        name = {
            "google": "GOOGLE_DRIVE_KEY", "drive": "GOOGLE_DRIVE_KEY",
            "dropbox": "DROPBOX_KEY", "onedrive": "ONEDRIVE_KEY",
        }.get((provider or "").lower().strip())
        if not name:
            return False, "Sağlayıcı adı 'google', 'dropbox' ya da 'onedrive' olmalı efendim."
        secrets.set(name, token)
        return True, f"{name} şifreli kasaya kaydedildi efendim."


cloud = CloudStorage()
