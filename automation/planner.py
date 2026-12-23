"""LUKA — görev planlayıcı ve adım yürütücü (Faz 5.4).

Kullanıcının cümlesini adımlara böler, her adımı sırayla çalıştırır,
hata olursa güvenli şekilde durur ve rapor verir.

Örnek: "araştırma dosyamı aç, içindeki notları incele ve bana özetle"
  → [dosya_özeti, notları_oku, özetle]
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

PRIORITY_HIGH = "yüksek"
PRIORITY_NORMAL = "normal"
PRIORITY_LOW = "düşük"


@dataclass
class Step:
    name: str
    action: str
    params: dict[str, Any] = field(default_factory=dict)
    status: str = "bekliyor"      # bekliyor | çalışıyor | tamam | hata | atlandı
    result: str = ""
    error: str = ""


@dataclass
class Task:
    title: str
    steps: list[Step] = field(default_factory=list)
    priority: str = PRIORITY_NORMAL
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    status: str = "bekliyor"      # bekliyor | çalışıyor | tamam | hata
    report: str = ""

    @property
    def progress(self) -> str:
        done = sum(1 for s in self.steps if s.status == "tamam")
        return f"{done}/{len(self.steps)}"


# --- cümleyi adımlara bölme --------------------------------------------------
_SPLIT_WORDS = (" ve ", ",", " sonra ", " ardından ", ";", " daha sonra ")

# fiil → eylem adı
_ACTION_WORDS: list[tuple[tuple[str, ...], str]] = [
    (("özetle", "özet", "kısaca anlat"), "summarize"),
    (("aç", "başlat", "çalıştır"), "open"),
    (("incele", "oku", "göz at", "bak"), "read"),
    (("ara", "bul", "listele"), "search"),
    (("kapat", "durdur"), "close"),
    (("hatırla", "kaydet"), "remember"),
]


def split_steps(text: str) -> list[str]:
    """Cümleyi adım parçalarına böl."""
    parts = [text.strip()]
    for sep in _SPLIT_WORDS:
        new: list[str] = []
        for part in parts:
            new.extend(p.strip() for p in part.split(sep) if p.strip())
        parts = new
    return [p for p in parts if p]


def _action_of(part: str) -> str:
    low = part.lower()
    for words, action in _ACTION_WORDS:
        if any(w in low for w in words):
            return action
    return "unknown"


def build_task(text: str) -> Task:
    """Kullanıcı cümlesinden görev planı çıkar."""
    parts = split_steps(text)
    steps: list[Step] = []
    for part in parts:
        steps.append(Step(name=part[:60], action=_action_of(part), params={"text": part}))
    priority = PRIORITY_NORMAL
    low = text.lower()
    if any(w in low for w in ("acil", "hemen", "öncelikli")):
        priority = PRIORITY_HIGH
    elif any(w in low for w in ("sonra", "acele değil", "müsait")):
        priority = PRIORITY_LOW
    return Task(title=text[:80], steps=steps, priority=priority)


class Executor:
    """Adımları sırayla çalıştırır; hata olursa durur."""

    def __init__(self, handlers: dict[str, Callable[[Step], tuple[bool, str]]] | None = None,
                 stop_on_error: bool = True) -> None:
        self.handlers = handlers or {}
        self.stop_on_error = stop_on_error
        self.history: list[Task] = []

    def run(self, task: Task) -> Task:
        task.status = "çalışıyor"
        lines: list[str] = []
        for step in task.steps:
            step.status = "çalışıyor"
            handler = self.handlers.get(step.action)
            if handler is None:
                step.status = "atlandı"
                step.result = f"'{step.action}' için yapabileceğim bir işlem yok efendim."
                lines.append(f"• {step.name}: {step.result}")
                if self.stop_on_error:
                    task.status = "hata"
                    task.report = "\n".join(lines)
                    self.history.append(task)
                    return task
                continue
            try:
                ok, message = handler(step)
            except Exception as exc:  # güvenli durma
                step.status = "hata"
                step.error = f"{type(exc).__name__}: {exc}"
                lines.append(f"• {step.name}: hata — {step.error}")
                if self.stop_on_error:
                    task.status = "hata"
                    task.report = "\n".join(lines)
                    self.history.append(task)
                    return task
                continue
            if ok:
                step.status = "tamam"
                step.result = message
            else:
                step.status = "hata"
                step.error = message
            lines.append(f"• {step.name}: {message}")
            if not ok and self.stop_on_error:
                task.status = "hata"
                task.report = "\n".join(lines)
                self.history.append(task)
                return task
        task.status = "tamam"
        task.report = "\n".join(lines)
        self.history.append(task)
        return task

    def last_report(self) -> str:
        if not self.history:
            return "Henüz bir görev çalıştırmadım efendim."
        return self.history[-1].report

    def summary(self) -> list[dict[str, Any]]:
        return [
            {"title": t.title, "status": t.status, "progress": t.progress,
             "priority": t.priority, "created_at": t.created_at}
            for t in self.history
        ]


# --- tekrarlanan görevler ----------------------------------------------------
def is_recurring(text: str) -> bool:
    low = (text or "").lower()
    return any(w in low for w in ("her gün", "her sabah", "her akşam", "her hafta",
                                  "her pazartesi", "her saat", "düzenli olarak"))
