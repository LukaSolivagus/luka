"""LUKA — güvenlik ve izin kapısı.

Varsayılan RET. İzin listesinde açıkça yazmayan her işlem reddedilir.
Her araç çağrısı buradan geçer; modüller kendi izin kararını vermez.
"""
from __future__ import annotations

from enum import Enum


class Level(str, Enum):
    ALLOW = "ALLOW"      # serbest çalışır
    CONFIRM = "CONFIRM"  # kullanıcı onayı gerekir
    DENY = "DENY"        # yasak


# (araç, eylem) -> seviye
PERMISSIONS: dict[tuple[str, str], Level] = {
    ("system_control", "info"): Level.ALLOW,
    ("system_control", "volume"): Level.ALLOW,
    ("system_control", "lock"): Level.CONFIRM,
    ("system_control", "sleep"): Level.CONFIRM,
    ("system_control", "shutdown"): Level.CONFIRM,
    ("application_control", "open"): Level.ALLOW,
    ("application_control", "close"): Level.CONFIRM,
    ("web_search", "search"): Level.ALLOW,
    ("ai", "cloud"): Level.CONFIRM,
    ("memory", "read"): Level.ALLOW,
    ("memory", "write"): Level.ALLOW,
    ("memory", "clear"): Level.CONFIRM,
    # Faz 5 — dosya işlemleri
    ("file_manager", "read"): Level.ALLOW,
    ("file_manager", "write"): Level.CONFIRM,
    ("file_manager", "delete"): Level.DENY,
    # Faz 5 — otomasyon ve entegrasyonlar
    ("automation", "run"): Level.ALLOW,
    ("automation", "recurring"): Level.CONFIRM,
    ("integration", "read"): Level.ALLOW,
    ("integration", "write"): Level.CONFIRM,
    ("integration", "send"): Level.CONFIRM,
    ("cloud_storage", "read"): Level.ALLOW,
    ("cloud_storage", "upload"): Level.CONFIRM,
    ("cloud_storage", "download"): Level.ALLOW,
    # Faz 5 — güvenlik
    ("security", "backup"): Level.ALLOW,
    ("security", "restore"): Level.CONFIRM,
    ("security", "audit"): Level.ALLOW,
}

# Kesinlikle yasak olan işlem adları (araç adından bağımsız)
FORBIDDEN_ACTIONS = {"delete_file", "format", "registry_delete", "payment", "read_credentials"}


class PermissionDenied(Exception):
    """İzin kapısı işlemi reddetti."""


def check(tool: str, action: str) -> Level:
    """İşlemin izin seviyesini döndür. Listede yoksa DENY."""
    if action in FORBIDDEN_ACTIONS:
        return Level.DENY
    return PERMISSIONS.get((tool, action), Level.DENY)


def is_allowed(tool: str, action: str) -> bool:
    """Onay gerektirmeyen, doğrudan çalışabilecek işlem mi?"""
    return check(tool, action) is Level.ALLOW


def needs_confirmation(tool: str, action: str) -> bool:
    return check(tool, action) is Level.CONFIRM


def require(tool: str, action: str) -> Level:
    """İzin yoksa PermissionDenied fırlat."""
    level = check(tool, action)
    if level is Level.DENY:
        raise PermissionDenied(f"'{tool}.{action}' işlemi izinli değil.")
    return level
