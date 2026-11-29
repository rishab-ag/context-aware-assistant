"""Privacy-conscious persistent operation metrics; no prompts or credentials."""
from dataclasses import dataclass
from pathlib import Path
import sqlite3


@dataclass(frozen=True)
class Operation:
    model: str
    purpose: str
    input_tokens: int | None
    output_tokens: int | None
    cached_input_tokens: int | None
    duration_seconds: float
    success: bool
    estimated_cost: str | None
    retries: int
    usage_source: str | None
    incomplete_reason: str | None = None
    reasoning_tokens: int | None = None


class Telemetry:
    def __init__(self, data_dir: str) -> None:
        path = Path(data_dir)
        path.mkdir(parents=True, exist_ok=True)
        self.path = path / "telemetry.sqlite3"
        with sqlite3.connect(self.path, timeout=5) as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS operations (
                id INTEGER PRIMARY KEY, model TEXT NOT NULL, purpose TEXT NOT NULL,
                input_tokens INTEGER, output_tokens INTEGER, cached_input_tokens INTEGER,
                duration_seconds REAL NOT NULL, success INTEGER NOT NULL,
                estimated_cost TEXT, retries INTEGER NOT NULL, usage_source TEXT
            )""")
            columns = {row[1] for row in conn.execute("PRAGMA table_info(operations)")}
            if "incomplete_reason" not in columns:
                conn.execute("ALTER TABLE operations ADD COLUMN incomplete_reason TEXT")
            if "reasoning_tokens" not in columns:
                conn.execute("ALTER TABLE operations ADD COLUMN reasoning_tokens INTEGER")

    def record_budget_violation(self) -> None:
        with sqlite3.connect(self.path, timeout=5) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS budget_violations (id INTEGER PRIMARY KEY)")
            conn.execute("INSERT INTO budget_violations DEFAULT VALUES")

    def record_chat(self, duration_seconds: float, success: bool) -> None:
        with sqlite3.connect(self.path, timeout=5) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS chat_metrics (id INTEGER PRIMARY KEY, duration_seconds REAL NOT NULL, success INTEGER NOT NULL)")
            conn.execute("INSERT INTO chat_metrics(duration_seconds, success) VALUES (?, ?)", (duration_seconds, success))

    def record(self, operation: Operation) -> None:
        with sqlite3.connect(self.path, timeout=5) as conn:
            conn.execute("INSERT INTO operations (model, purpose, input_tokens, output_tokens, cached_input_tokens, duration_seconds, success, estimated_cost, retries, usage_source, incomplete_reason, reasoning_tokens) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (operation.model, operation.purpose, operation.input_tokens, operation.output_tokens, operation.cached_input_tokens, operation.duration_seconds, operation.success, operation.estimated_cost, operation.retries, operation.usage_source, operation.incomplete_reason, operation.reasoning_tokens))

    def operations(self) -> list[Operation]:
        with sqlite3.connect(self.path, timeout=5) as conn:
            rows = conn.execute("SELECT model, purpose, input_tokens, output_tokens, cached_input_tokens, duration_seconds, success, estimated_cost, retries, usage_source, incomplete_reason, reasoning_tokens FROM operations ORDER BY id").fetchall()
        return [Operation(*row[:6], bool(row[6]), *row[7:]) for row in rows]
