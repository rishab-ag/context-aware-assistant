"""User-scoped SQLite storage for immutable conversation evidence."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Iterator


@dataclass(frozen=True)
class Message:
    message_id: int
    user_id: str
    session_id: str
    role: str
    content: str
    timestamp: datetime
    processing_status: str


def _timestamp(value: datetime) -> str:
    """Treat naive times as UTC; normalize all values to fixed-width UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


class MemoryStore:
    """A connection per operation; each successful write is committed immediately."""

    def __init__(self, data_dir: str) -> None:
        directory = Path(data_dir)
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "pilot.sqlite3"
        with self._connection() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY NOT NULL
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS sessions (
                user_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                PRIMARY KEY (user_id, session_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS messages (
                message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                processing_status TEXT NOT NULL CHECK (processing_status IN ('pending', 'processed', 'failed')),
                UNIQUE (user_id, message_id),
                FOREIGN KEY (user_id, session_id) REFERENCES sessions(user_id, session_id)
            )""")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(user_id, session_id, timestamp, message_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_recent ON messages(user_id, timestamp DESC, message_id DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_pending ON messages(user_id, role, processing_status, timestamp, message_id)")

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def create_user(self, user_id: str) -> None:
        with self._connection() as conn:
            conn.execute("INSERT INTO users(user_id) VALUES (?) ON CONFLICT(user_id) DO NOTHING", (user_id,))

    def create_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        started_at = _timestamp(ts)
        with self._connection() as conn:
            conn.execute("INSERT INTO sessions(user_id, session_id, started_at) VALUES (?, ?, ?) ON CONFLICT(user_id, session_id) DO NOTHING", (user_id, session_id, started_at))
            row = conn.execute("SELECT started_at, ended_at FROM sessions WHERE user_id = ? AND session_id = ?", (user_id, session_id)).fetchone()
            if row["started_at"] != started_at or row["ended_at"] is not None:
                raise ValueError("Session already exists with a different start or has ended")

    def start_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        """Create user and session atomically, or accept an identical start retry."""
        started_at = _timestamp(ts)
        with self._connection() as conn:
            conn.execute("INSERT INTO users(user_id) VALUES (?) ON CONFLICT(user_id) DO NOTHING", (user_id,))
            conn.execute("INSERT INTO sessions(user_id, session_id, started_at) VALUES (?, ?, ?) ON CONFLICT(user_id, session_id) DO NOTHING", (user_id, session_id, started_at))
            row = conn.execute("SELECT started_at, ended_at FROM sessions WHERE user_id = ? AND session_id = ?", (user_id, session_id)).fetchone()
            if row["started_at"] != started_at or row["ended_at"] is not None:
                raise ValueError("Session already exists with a different start or has ended")

    def end_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        ended_at = _timestamp(ts)
        with self._connection() as conn:
            row = conn.execute("SELECT started_at, ended_at FROM sessions WHERE user_id = ? AND session_id = ?", (user_id, session_id)).fetchone()
            if row is None:
                raise ValueError("Session does not exist for user")
            if ended_at < row["started_at"]:
                raise ValueError("Session end precedes its start")
            if row["ended_at"] is not None and row["ended_at"] != ended_at:
                raise ValueError("Session already ended at a different time")
            conn.execute("UPDATE sessions SET ended_at = ? WHERE user_id = ? AND session_id = ? AND ended_at IS NULL", (ended_at, user_id, session_id))

    def add_message(self, user_id: str, session_id: str, role: str, content: str, ts: datetime, processing_status: str = "pending") -> int:
        with self._connection() as conn:
            cursor = conn.execute("INSERT INTO messages(user_id, session_id, role, content, timestamp, processing_status) VALUES (?, ?, ?, ?, ?, ?)", (user_id, session_id, role, content, _timestamp(ts), processing_status))
            assert cursor.lastrowid is not None
            return cursor.lastrowid

    @staticmethod
    def _messages(rows: list[sqlite3.Row]) -> list[Message]:
        return [Message(row["message_id"], row["user_id"], row["session_id"], row["role"], row["content"], datetime.fromisoformat(row["timestamp"]), row["processing_status"]) for row in rows]

    def session_history(self, user_id: str, session_id: str) -> list[Message]:
        with self._connection() as conn:
            rows = conn.execute("SELECT * FROM messages WHERE user_id = ? AND session_id = ? ORDER BY timestamp, message_id", (user_id, session_id)).fetchall()
            return self._messages(rows)

    def recent_history(self, user_id: str, limit: int) -> list[Message]:
        """Return newest first, with insertion sequence breaking timestamp ties."""
        if limit < 0:
            raise ValueError("limit must be non-negative")
        with self._connection() as conn:
            rows = conn.execute("SELECT * FROM messages WHERE user_id = ? ORDER BY timestamp DESC, message_id DESC LIMIT ?", (user_id, limit)).fetchall()
            return self._messages(rows)

    def unprocessed_messages(self, user_id: str) -> list[Message]:
        with self._connection() as conn:
            rows = conn.execute("SELECT * FROM messages WHERE user_id = ? AND role = 'user' AND processing_status = 'pending' ORDER BY timestamp, message_id", (user_id,)).fetchall()
            return self._messages(rows)

    def update_processing_status(self, user_id: str, message_id: int, status: str) -> None:
        with self._connection() as conn:
            cursor = conn.execute("UPDATE messages SET processing_status = ? WHERE user_id = ? AND message_id = ? AND role = 'user'", (status, user_id, message_id))
            if cursor.rowcount != 1:
                raise ValueError("User message does not exist for user")

    def get_message(self, user_id: str, message_id: int) -> Message | None:
        """Read one message only within its owner's scope."""
        with self._connection() as conn:
            rows = conn.execute("SELECT * FROM messages WHERE user_id = ? AND message_id = ?", (user_id, message_id)).fetchall()
            messages = self._messages(rows)
            return messages[0] if messages else None

    def prior_session_messages(self, user_id: str, session_id: str, before_id: int, limit: int) -> list[Message]:
        """Return a bounded, oldest-first window preceding the source insertion."""
        if limit < 0:
            raise ValueError("limit must be non-negative")
        with self._connection() as conn:
            rows = conn.execute("SELECT * FROM messages WHERE user_id = ? AND session_id = ? AND message_id < ? AND timestamp <= (SELECT timestamp FROM messages WHERE user_id = ? AND message_id = ?) ORDER BY message_id DESC LIMIT ?", (user_id, session_id, before_id, user_id, before_id, limit)).fetchall()
            return self._messages(list(reversed(rows)))
