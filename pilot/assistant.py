"""Public interface required by the evaluation harness."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from pilot.memory.store import MemoryStore


@dataclass
class Reply:
    text: str
    input_tokens: int


class Assistant:
    def __init__(self, data_dir: str, config: dict | None = None) -> None:
        self._store = MemoryStore(data_dir)

    def start_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        self._store.start_session(user_id, session_id, ts)

    def chat(self, user_id: str, session_id: str, message: str, ts: datetime) -> Reply:
        raise NotImplementedError("Reply generation is not implemented yet")

    def end_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        self._store.end_session(user_id, session_id, ts)
