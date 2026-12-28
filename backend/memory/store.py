from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class MemoryEvent:
    user_id: str
    query: str
    created_at: datetime


def _validate(user_id: str, query: str) -> tuple[str, str]:
    user_id = user_id.strip()
    query = query.strip()
    if not user_id or len(user_id) > 128:
        raise ValueError("user_id must be a non-empty value of at most 128 characters")
    if not query or len(query) > 2000:
        raise ValueError("query must be between 1 and 2000 characters")
    return user_id, query


class InMemoryHistory:
    """Small adapter used by unit tests and local, ephemeral sessions."""

    def __init__(self) -> None:
        self._events: list[MemoryEvent] = []

    def add(self, user_id: str, query: str) -> MemoryEvent:
        user_id, query = _validate(user_id, query)
        event = MemoryEvent(user_id, query, datetime.now(timezone.utc))
        self._events.append(event)
        return event

    def list(self, user_id: str, limit: int = 20) -> list[MemoryEvent]:
        return [event for event in self._events if event.user_id == user_id][-max(1, min(limit, 100)) :]


class SQLiteMemoryStore:
    """Persistent long-term memory with a tiny, parameterized SQLite interface."""

    def __init__(self, path: str = "data/memory.db") -> None:
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path, check_same_thread=False)
        self._connection.execute(
            "CREATE TABLE IF NOT EXISTS memory_events ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, "
            "query TEXT NOT NULL, created_at TEXT NOT NULL)"
        )
        self._connection.execute("CREATE INDEX IF NOT EXISTS idx_memory_user_time ON memory_events(user_id, created_at DESC)")
        self._connection.commit()

    def add(self, user_id: str, query: str) -> MemoryEvent:
        user_id, query = _validate(user_id, query)
        created_at = datetime.now(timezone.utc)
        self._connection.execute(
            "INSERT INTO memory_events(user_id, query, created_at) VALUES (?, ?, ?)",
            (user_id, query, created_at.isoformat()),
        )
        self._connection.commit()
        return MemoryEvent(user_id, query, created_at)

    def list(self, user_id: str, limit: int = 20) -> list[MemoryEvent]:
        user_id, _ = _validate(user_id, "memory query")
        safe_limit = max(1, min(limit, 100))
        rows = self._connection.execute(
            "SELECT user_id, query, created_at FROM memory_events WHERE user_id = ? "
            "ORDER BY created_at DESC LIMIT ?",
            (user_id, safe_limit),
        ).fetchall()
        return [MemoryEvent(row[0], row[1], datetime.fromisoformat(row[2])) for row in rows]

    def close(self) -> None:
        self._connection.close()
