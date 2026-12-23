"""LUKA — dosya servisleri (Faz 5.2).

Bulut depolama (Drive/Dropbox/OneDrive) bağlanmadıysa yerel dosya
sistemini kullanır: izinli alanlarda arama, klasör özeti, içerik
okuma. Bağlantı anahtarları `security.secret_store` üzerinden okunur.
"""
from __future__ import annotations

from pathlib import Path

from integrations.base import Service
from tools import file_manager


class FilesService(Service):
    name = "Dosya servisi"
    secret_name = "CLOUD_STORAGE_KEY"

    def describe(self) -> str:
        return "Yerel dosyalarda arar; bulut depolama bağlanırsa oradan da okur."

    def test(self) -> tuple[bool, str]:
        if self.configured():
            return True, "Bulut depolama anahtarı tanımlı."
        return True, "Yerel dosya servisi hazır efendim."

    def find(self, pattern: str, folder: str | None = None, limit: int = 20) -> list[str]:
        from config import settings

        roots = [folder] if folder else [str(settings.ROOT_DIR)]
        out: list[str] = []
        for root in roots:
            result = file_manager.search_files(root, pattern, limit=limit)
            if result.ok and isinstance(result.data, list):
                out.extend(result.data)
        return out[:limit]

    def summary(self, folder: str) -> str:
        result = file_manager.folder_summary(folder)
        return result.message


files_service = FilesService()
