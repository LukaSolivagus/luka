"""LUKA — görev yönetimi (Faz 5.4).

Görevleri saklar, önceliklendirir, tekrarlayanları listeler ve
planlayıcı (automation.planner) ile birlikte çalışır.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from config import settings

TASKS_FILE = settings.DATA_DIR / "tasks.json"

PRIORITY_ORDER = {"yüksek": 0, "normal": 1, "düşük": 2}


@dataclass
class TaskItem:
    id: int
    title: str
    priority: str = "normal"
    status: str = "bekliyor"        # bekliyor | tamam | iptal
    recurring: str = ""             # "her gün", "her hafta" ...
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    due: str = ""
    notes: str = ""


class TaskManager:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else TASKS_FILE
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.items: list[TaskItem] = []
        self._load()

    # --- kalıcılık -----------------------------------------------------------
    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.items = [TaskItem(**t) for t in raw]
        except Exception:
            self.items = []

    def _save(self) -> None:
        try:
            self.path.write_text(
                json.dumps([asdict(t) for t in self.items], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    # --- işlemler ------------------------------------------------------------
    def add(self, title: str, priority: str = "normal", recurring: str = "",
            due: str = "", notes: str = "") -> TaskItem:
        new_id = (max((t.id for t in self.items), default=0) + 1)
        item = TaskItem(new_id, title.strip(), priority, "bekliyor", recurring, due=due, notes=notes)
        self.items.append(item)
        self._save()
        return item

    def complete(self, task_id: int) -> bool:
        for t in self.items:
            if t.id == task_id:
                t.status = "tamam"
                self._save()
                return True
        return False

    def remove(self, task_id: int) -> bool:
        before = len(self.items)
        self.items = [t for t in self.items if t.id != task_id]
        self._save()
        return len(self.items) < before

    def pending(self) -> list[TaskItem]:
        return sorted(
            [t for t in self.items if t.status == "bekliyor"],
            key=lambda t: (PRIORITY_ORDER.get(t.priority, 1), t.id),
        )

    def recurring(self) -> list[TaskItem]:
        return [t for t in self.items if t.recurring]

    def report(self) -> str:
        open_items = self.pending()
        if not open_items:
            return "Bekleyen görev yok efendim."
        lines = [f"• [{t.priority}] {t.title}" + (f" ({t.recurring})" if t.recurring else "")
                 for t in open_items[:10]]
        return "Bekleyen görevler:\n" + "\n".join(lines)

    def as_dicts(self) -> list[dict[str, Any]]:
        return [asdict(t) for t in self.items]


# Uygulama genelinde tek görev yöneticisi
tasks = TaskManager()
