"""LUKA — işlem kayıtları (Faz 5.3).

Her araç çağrısı, izin kararı ve onay buraya yazılır. Kayıtlar
`data/audit.log` dosyasına JSON satırı olarak eklenir ve son kayıtlar
hemen okunabilir (arayüzdeki "İşlem Kayıtları" paneli bunu kullanır).
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from config import settings

AUDIT_FILE = settings.DATA_DIR / "audit.log"
MAX_READ = 200


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class AuditLog:
    """İşlem kaydı tutar. Dosya yazımı hata verse bile uygulama çökmez."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else AUDIT_FILE
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._memory: list[dict[str, Any]] = []

    # --- yazma ---------------------------------------------------------------
    def record(self, action: str, *, tool: str = "", target: str = "",
               decision: str = "allow", ok: bool = True, detail: str = "",
               actor: str = "user") -> dict[str, Any]:
        entry = {
            "time": _now(),
            "actor": actor,
            "action": action,
            "tool": tool,
            "target": target,
            "decision": decision,
            "ok": bool(ok),
            "detail": detail[:300],
        }
        self._memory.append(entry)
        if len(self._memory) > MAX_READ:
            self._memory = self._memory[-MAX_READ:]
        try:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception:
            pass
        return entry

    # --- okuma ---------------------------------------------------------------
    def tail(self, limit: int = 50) -> list[dict[str, Any]]:
        """Son kayıtlar (dosyadan; dosya yoksa bellekten)."""
        if not self.path.exists():
            return self._memory[-limit:]
        try:
            lines = self.path.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            return self._memory[-limit:]
        out: list[dict[str, Any]] = []
        for line in lines[-limit:]:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
        return out

    def denied(self, limit: int = 20) -> list[dict[str, Any]]:
        return [e for e in self.tail(MAX_READ) if e.get("decision") == "deny"][-limit:]

    def clear(self) -> None:
        self._memory.clear()
        try:
            self.path.write_text("", encoding="utf-8")
        except Exception:
            pass


# Uygulama genelinde tek kayıt defteri
audit = AuditLog()
