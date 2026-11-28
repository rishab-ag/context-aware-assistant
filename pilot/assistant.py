"""Public interface required by the evaluation harness."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Reply:
    text: str
    input_tokens: int


class Assistant:
    def __init__(self, data_dir: str, config: dict | None = None) -> None:
        raise NotImplementedError("Assistant persistence and orchestration are not implemented yet")

    def start_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        raise NotImplementedError("Session management is not implemented yet")

    def chat(self, user_id: str, session_id: str, message: str, ts: datetime) -> Reply:
        raise NotImplementedError("Reply generation is not implemented yet")

    def end_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        raise NotImplementedError("Session management is not implemented yet")
