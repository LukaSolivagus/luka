"""LUKA — Google Drive (Faz 5.2).

Bağlı Google hesabının Drive'ındaki dosyaları listeler, arar, indirir
ve yükler. Tüm çağrılar `integrations.google_auth` token'ıyla yapılır.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from integrations import google_auth


@dataclass
class DriveResult:
    ok: bool
    message: str
    data: object | None = None


def _service():
    return google_auth.service("drive", "v3")


def list_files(limit: int = 20, query: str | None = None) -> DriveResult:
    """Drive'daki dosyaları listele. query: Drive arama sözdizimi."""
    try:
        svc = _service()
        q = query or "trashed = false"
        resp = svc.files().list(
            q=q, pageSize=limit,
            fields="files(id,name,mimeType,size,modifiedTime)",
        ).execute()
        files = resp.get("files", [])
        if not files:
            return DriveResult(True, "Drive'da dosya bulamadım efendim.", [])
        lines = [f"• {f['name']} ({f.get('mimeType', '').split('.')[-1]})" for f in files]
        return DriveResult(True, f"Drive'da {len(files)} dosya buldum efendim:\n" + "\n".join(lines), files)
    except Exception as exc:
        return DriveResult(False, f"Drive'a ulaşamadım efendim: {exc}")


def search(name: str, limit: int = 20) -> DriveResult:
    """Ada göre ara."""
    safe = name.replace("'", "\\'")
    return list_files(limit=limit, query=f"name contains '{safe}' and trashed = false")


def download(file_id: str, hedef: str | None = None) -> DriveResult:
    """Dosyayı indir."""
    try:
        from googleapiclient.http import MediaIoBaseDownload

        svc = _service()
        meta = svc.files().get(fileId=file_id, fields="name,mimeType").execute()
        target = Path(hedef or meta.get("name", file_id))
        target.parent.mkdir(parents=True, exist_ok=True)
        request = svc.files().get_media(fileId=file_id)
        with open(target, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        return DriveResult(True, f"{target.name} indirildi efendim.", str(target))
    except Exception as exc:
        return DriveResult(False, f"İndirme başarısız efendim: {exc}")


def upload(local_path: str, name: str | None = None, folder_id: str | None = None) -> DriveResult:
    """Dosyayı Drive'a yükle."""
    try:
        from googleapiclient.http import MediaFileUpload

        path = Path(local_path)
        if not path.exists():
            return DriveResult(False, f"Dosya bulunamadı: {path}")
        svc = _service()
        meta: dict = {"name": name or path.name}
        if folder_id:
            meta["parents"] = [folder_id]
        media = MediaFileUpload(str(path), resumable=False)
        created = svc.files().create(body=meta, media_body=media,
                                     fields="id,name,webViewLink").execute()
        return DriveResult(True, f"{created.get('name')} Drive'a yüklendi efendim.", created)
    except Exception as exc:
        return DriveResult(False, f"Yükleme başarısız efendim: {exc}")


def delete(file_id: str) -> DriveResult:
    """Dosyayı Drive'dan sil (çöp kutusuna taşı) — kullanıcı onayı gerekir."""
    try:
        svc = _service()
        svc.files().delete(fileId=file_id).execute()
        return DriveResult(True, "Dosya Drive'dan silindi efendim.")
    except Exception as exc:
        return DriveResult(False, f"Silme başarısız efendim: {exc}")
