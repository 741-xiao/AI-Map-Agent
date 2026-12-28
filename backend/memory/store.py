from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass
class MemoryEvent:
    user_id: str
    query: str
    created_at: datetime

class InMemoryHistory:
    def __init__(self): self._events: list[MemoryEvent] = []
    def add(self, user_id: str, query: str) -> MemoryEvent:
        event = MemoryEvent(user_id, query, datetime.now(timezone.utc)); self._events.append(event); return event
    def list(self, user_id: str) -> list[MemoryEvent]: return [e for e in self._events if e.user_id == user_id]
