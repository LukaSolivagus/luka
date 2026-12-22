"""LUKA — SQLite veritabanı katmanı.

Bağlantı, tablo oluşturma ve temel sorgular burada.
Hafıza politikası memory_manager'da; arama sıralaması memory_search'te.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    role      TEXT NOT NULL,          -- 'user' | 'assistant'
    content   TEXT NOT NULL,
    intent    TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memories (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    key       TEXT,
    content   TEXT NOT NULL,
    tags      TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS preferences (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_created ON messages(created_at);
CREATE INDEX IF NOT EXISTS idx_memories_created ON memories(created_at);
"""


class Database:
    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else settings.DATABASE_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    # --- genel ---------------------------------------------------------------
    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        cur = self._conn.execute(sql, params)
        self._conn.commit()
        return cur

    def query(self, sql: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        return self._conn.execute(sql, params).fetchall()

    def close(self) -> None:
        self._conn.close()

    # --- mesajlar ------------------------------------------------------------
    def add_message(self, role: str, content: str, intent: str | None = None) -> int:
        cur = self.execute(
            "INSERT INTO messages(role, content, intent, created_at) VALUES (?,?,?,?)",
            (role, content, intent, datetime.now().isoformat(timespec="seconds")),
        )
        return int(cur.lastrowid)

    def recent_messages(self, limit: int = 20) -> list[sqlite3.Row]:
        rows = self.query(
            "SELECT * FROM messages ORDER BY id DESC LIMIT ?", (limit,)
        )
        return list(reversed(rows))

    # --- anılar --------------------------------------------------------------
    def add_memory(self, content: str, key: str | None = None, tags: str = "") -> int:
        cur = self.execute(
            "INSERT INTO memories(key, content, tags, created_at) VALUES (?,?,?,?)",
            (key, content, tags, datetime.now().isoformat(timespec="seconds")),
        )
        return int(cur.lastrowid)

    def find_memories(self, term: str, limit: int = 10) -> list[sqlite3.Row]:
        like = f"%{term}%"
        return self.query(
            "SELECT * FROM memories WHERE content LIKE ? OR key LIKE ? OR tags LIKE ? "
            "ORDER BY id DESC LIMIT ?",
            (like, like, like, limit),
        )

    def all_memories(self, limit: int = 50) -> list[sqlite3.Row]:
        return self.query("SELECT * FROM memories ORDER BY id DESC LIMIT ?", (limit,))

    def delete_memories(self) -> int:
        cur = self.execute("DELETE FROM memories")
        return cur.rowcount

    # --- tercihler -----------------------------------------------------------
    def set_preference(self, key: str, value: str) -> None:
        self.execute(
            "INSERT INTO preferences(key, value, updated_at) VALUES (?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, value, datetime.now().isoformat(timespec="seconds")),
        )

    def get_preference(self, key: str, default: str | None = None) -> str | None:
        rows = self.query("SELECT value FROM preferences WHERE key=?", (key,))
        return rows[0]["value"] if rows else default
