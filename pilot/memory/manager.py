"""Transactional, user-scoped persistence of evidence-linked memory candidates."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re
import sqlite3
from uuid import uuid4

from pilot.memory.extractor import MemoryExtractor, _in_question
from pilot.memory.entity_resolver import _contains, _mentioned
from pilot.memory.schemas import Account, ExtractionResult, MemoryCandidate, Stakeholder
from pilot.memory.store import MemoryStore, _timestamp


@dataclass(frozen=True)
class Decision:
    action: str
    reason: str
    memory_id: str | None


def _key(value: str) -> str:
    return " ".join(value.casefold().split())


def _correction(quote: str) -> bool:
    return re.search(r"\b(?:now|instead|correct(?:ion|ed)?|changed|replac(?:e|es|ed|ement)|no longer)\b", quote, re.IGNORECASE) is not None


class MemoryManager:
    def __init__(self, store: MemoryStore) -> None:
        self.store = store
        with store._connection() as conn:
            for sql in SCHEMA:
                conn.execute(sql)

    def identities(self, user_id: str) -> tuple[Account, ...]:
        with self.store._connection() as conn:
            accounts = conn.execute("SELECT account_id, name FROM accounts WHERE user_id = ? ORDER BY account_id", (user_id,)).fetchall()
            result = []
            for account in accounts:
                aid = account["account_id"]
                aliases = tuple(r[0] for r in conn.execute("SELECT alias FROM account_aliases WHERE user_id = ? AND account_id = ? ORDER BY alias", (user_id, aid)))
                people = conn.execute("SELECT stakeholder_id, name FROM stakeholders WHERE user_id = ? AND account_id = ? ORDER BY stakeholder_id", (user_id, aid)).fetchall()
                result.append(Account(user_id=user_id, account_id=aid, name=account["name"], aliases=aliases, stakeholders=tuple(Stakeholder(stakeholder_id=p["stakeholder_id"], name=p["name"]) for p in people)))
            return tuple(result)

    def add_alias(self, user_id: str, account_id: str, alias: str, message_id: int, quote: str) -> None:
        """Associate an exact alias supported by a user's statement; caller determines association."""
        with self.store._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            source = self._source(conn, user_id, message_id)
            if not alias.strip() or not quote.strip() or quote not in source["content"] or not _contains(quote, alias) or _in_question(quote, source["content"]):
                raise ValueError("Alias requires source evidence")
            account = conn.execute("SELECT name FROM accounts WHERE user_id = ? AND account_id = ?", (user_id, account_id)).fetchone()
            if account is None or not _contains(quote, account["name"]):
                raise ValueError("Alias association requires the owned account name in the quotation")
            duplicate = conn.execute("SELECT 1 FROM accounts WHERE user_id = ? AND name_key = ? AND account_id != ?", (user_id, _key(alias), account_id)).fetchone()
            if duplicate:
                raise ValueError("Alias conflicts with another account name")
            conn.execute("INSERT INTO account_aliases(user_id, account_id, alias, alias_key, source_message_id, quote) VALUES (?, ?, ?, ?, ?, ?)", (user_id, account_id, alias, _key(alias), message_id, quote))

    @staticmethod
    def _source(conn: sqlite3.Connection, user_id: str, message_id: int) -> sqlite3.Row:
        row = conn.execute("SELECT * FROM messages WHERE user_id = ? AND message_id = ? AND role = 'user'", (user_id, message_id)).fetchone()
        if row is None:
            raise ValueError("Source is not an owned user message")
        return row

    def extract_and_process(self, user_id: str, message_id: int, extractor: MemoryExtractor) -> tuple[Decision, ...]:
        """Extract with database-owned identities; never hold a write lock across a model call."""
        extraction = extractor.extract(user_id, message_id, self.identities(user_id))
        return self.process(user_id, message_id, extraction)

    def process(self, user_id: str, message_id: int, extraction: ExtractionResult) -> tuple[Decision, ...]:
        if not isinstance(extraction, ExtractionResult):
            raise TypeError("Expected ExtractionResult")
        with self.store._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            source = self._source(conn, user_id, message_id)
            if conn.execute("SELECT 1 FROM memory_processing WHERE user_id = ? AND message_id = ?", (user_id, message_id)).fetchone():
                rows = conn.execute("SELECT action, reason, memory_id FROM memory_decisions WHERE user_id = ? AND message_id = ? ORDER BY ordinal", (user_id, message_id)).fetchall()
                return tuple(Decision(*row) for row in rows)
            if source["processing_status"] == "processed":
                raise ValueError("Message was processed outside the memory manager")
            decisions = []
            for candidate in extraction.candidates:
                conn.execute("SAVEPOINT candidate")
                decision = self._apply(conn, user_id, source, candidate)
                if decision.action == "IGNORE":
                    conn.execute("ROLLBACK TO candidate")
                conn.execute("RELEASE candidate")
                decisions.append(decision)
            for rejection in extraction.rejected:
                decisions.append(Decision("IGNORE", "Extraction rejected candidate: " + rejection.reason, None))
            conn.execute("INSERT INTO memory_processing(user_id, message_id) VALUES (?, ?)", (user_id, message_id))
            for index, decision in enumerate(decisions):
                conn.execute("INSERT INTO memory_decisions(user_id, message_id, ordinal, action, reason, memory_id) VALUES (?, ?, ?, ?, ?, ?)", (user_id, message_id, index, decision.action, decision.reason, decision.memory_id))
            conn.execute("UPDATE messages SET processing_status = 'processed' WHERE user_id = ? AND message_id = ?", (user_id, message_id))
            return tuple(decisions)

    def _apply(self, conn: sqlite3.Connection, user_id: str, source: sqlite3.Row, c: MemoryCandidate) -> Decision:
        quote = c.source_quote
        if c.source_message_id != source["message_id"] or _timestamp(c.recorded_at) != source["timestamp"]:
            return Decision("IGNORE", "Source message or recorded time mismatch", None)
        if not quote.strip() or quote not in source["content"] or _in_question(quote, source["content"]):
            return Decision("IGNORE", "Missing or invalid source quotation", None)
        if not all(x.strip() for x in (c.subject, c.attribute, c.value, c.memory_type)) or not _contains(_key(quote), _key(c.value)):
            return Decision("IGNORE", "Value is not supported literally by the quotation", None)
        if c.memory_type not in {"account", "stakeholder", "business_fact", "account_preference", "stakeholder_preference", "event", "commitment", "deadline", "other"}:
            return Decision("IGNORE", "Unsupported memory type", None)
        if c.effective_at is not None:
            stamp = c.effective_at.isoformat()
            utc_z = stamp[:-6] + "Z" if stamp.endswith("+00:00") else stamp
            if c.effective_at.utcoffset() is None or (stamp not in quote and utc_z not in quote):
                return Decision("IGNORE", "Effective time lacks explicit source evidence", None)
        if c.account.status not in ("new", "resolved"):
            return Decision("IGNORE", "Account or stakeholder identity is unresolved or ambiguous", None)
        if c.account.status == "new":
            if c.assertion_status != "confirmed" or not c.account.name or c.account.account_id is not None or not _contains(quote, c.account.name):
                return Decision("IGNORE", "New account requires an explicit name in the quotation", None)
            rows = conn.execute("SELECT account_id FROM accounts WHERE user_id = ? AND name_key = ? UNION SELECT account_id FROM account_aliases WHERE user_id = ? AND alias_key = ?", (user_id, _key(c.account.name), user_id, _key(c.account.name))).fetchall()
            if len(rows) > 1:
                return Decision("IGNORE", "Account name is ambiguous", None)
            if rows:
                account_id = rows[0][0]
            else:
                account_id = uuid4().hex
                conn.execute("INSERT INTO accounts(user_id, account_id, name, name_key, source_message_id, quote) VALUES (?, ?, ?, ?, ?, ?)", (user_id, account_id, c.account.name, _key(c.account.name), source["message_id"], quote))
        else:
            account_id = c.account.account_id
            if not account_id or conn.execute("SELECT 1 FROM accounts WHERE user_id = ? AND account_id = ?", (user_id, account_id)).fetchone() is None:
                return Decision("IGNORE", "Account is not owned by user", None)
        stored = conn.execute("SELECT account_id, name FROM accounts WHERE user_id = ?", (user_id,)).fetchall()
        account_snapshots = []
        for entry in stored:
            aliases = tuple(r[0] for r in conn.execute("SELECT alias FROM account_aliases WHERE user_id = ? AND account_id = ?", (user_id, entry["account_id"])))
            account_snapshots.append(Account(user_id=user_id, account_id=entry["account_id"], name=entry["name"], aliases=aliases))
        named = _mentioned(source["content"], tuple(account_snapshots))
        if named and account_id not in {a.account_id for a in named}:
            return Decision("IGNORE", "Explicit source references a different account", None)
        if len(named) > 1 and account_id not in {a.account_id for a in _mentioned(quote, tuple(account_snapshots))}:
            return Decision("IGNORE", "Account is ambiguous within multi-account source", None)
        person_id = c.account.stakeholder_id
        if person_id:
            person = conn.execute("SELECT name FROM stakeholders WHERE user_id = ? AND account_id = ? AND stakeholder_id = ?", (user_id, account_id, person_id)).fetchone()
            if person is None or not _contains(c.subject, person["name"]):
                return Decision("IGNORE", "Stakeholder does not belong to this account or match subject", None)
        elif c.memory_type == "stakeholder":
            if not _contains(quote, c.subject):
                return Decision("IGNORE", "New stakeholder name not explicitly evidenced", None)
            person = conn.execute("SELECT stakeholder_id FROM stakeholders WHERE user_id = ? AND account_id = ? AND name_key = ?", (user_id, account_id, _key(c.subject))).fetchone()
            person_id = person[0] if person else uuid4().hex
            if not person:
                conn.execute("INSERT INTO stakeholders(user_id, account_id, stakeholder_id, name, name_key, source_message_id, quote) VALUES (?, ?, ?, ?, ?, ?, ?)", (user_id, account_id, person_id, c.subject, _key(c.subject), source["message_id"], quote))
        else:
            person = conn.execute("SELECT stakeholder_id FROM stakeholders WHERE user_id = ? AND account_id = ? AND name_key = ?", (user_id, account_id, _key(c.subject))).fetchone()
            person_id = person[0] if person else None
        if c.memory_type == "stakeholder_preference" and person_id is None:
            return Decision("IGNORE", "Stakeholder preference requires a known stakeholder in this account", None)
        rows = conn.execute("SELECT * FROM memories WHERE user_id = ? AND account_id = ? AND subject_key = ? AND attribute_key = ? AND memory_type = ? AND scope = ? AND lifecycle IN ('active', 'disputed') ORDER BY recorded_at, memory_id", (user_id, account_id, _key(c.subject), _key(c.attribute), c.memory_type, c.scope)).fetchall()
        for row in rows:
            if (source["timestamp"] >= row["recorded_at"] and _key(row["value"]) == _key(c.value) and row["assertion_status"] == c.assertion_status and row["event_status"] == c.event_status and row["effective_at"] == (_timestamp(c.effective_at) if c.effective_at else None)):
                conn.execute("INSERT OR IGNORE INTO memory_sources(user_id, memory_id, message_id, quote) VALUES (?, ?, ?, ?)", (user_id, row["memory_id"], source["message_id"], quote))
                return Decision("DEDUPLICATE", "Equivalent memory; source retained", row["memory_id"])
        event = c.memory_type in ("event", "commitment", "deadline")
        conflict = [r for r in rows if r["assertion_status"] == "confirmed" and r["scope"] == "durable"]
        supersede = bool(conflict and not event and c.assertion_status == "confirmed" and c.scope == "durable" and _correction(quote) and all(r["lifecycle"] == "active" and source["timestamp"] >= r["recorded_at"] for r in conflict))
        disputed = bool(conflict and not event and not supersede and c.assertion_status == "confirmed" and c.scope == "durable")
        if supersede:
            valid_to = _timestamp(c.effective_at) if c.effective_at else source["timestamp"]
            for old in conflict:
                conn.execute("UPDATE memories SET lifecycle = 'superseded', valid_to = ?, changed_recorded_at = ? WHERE user_id = ? AND memory_id = ?", (valid_to, source["timestamp"], user_id, old["memory_id"]))
        elif disputed:
            for old in conflict:
                conn.execute("UPDATE memories SET lifecycle = 'disputed', changed_recorded_at = COALESCE(changed_recorded_at, ?) WHERE user_id = ? AND memory_id = ?", (source["timestamp"], user_id, old["memory_id"]))
        memory_id = uuid4().hex
        lifecycle = "disputed" if disputed or c.assertion_status == "disputed" else "active"
        conn.execute("""INSERT INTO memories(user_id, account_id, memory_id, stakeholder_id, subject, subject_key, memory_type, attribute, attribute_key, value, assertion_status, recorded_at, effective_at, valid_from, valid_to, lifecycle, changed_recorded_at, scope, event_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?)""", (user_id, account_id, memory_id, person_id, c.subject, _key(c.subject), c.memory_type, c.attribute, _key(c.attribute), c.value, c.assertion_status, source["timestamp"], _timestamp(c.effective_at) if c.effective_at else None, _timestamp(c.effective_at) if c.effective_at else None, lifecycle, source["timestamp"] if lifecycle == "disputed" else None, c.scope, c.event_status))
        conn.execute("INSERT INTO memory_sources(user_id, memory_id, message_id, quote) VALUES (?, ?, ?, ?)", (user_id, memory_id, source["message_id"], quote))
        related = conn.execute("SELECT 1 FROM memories WHERE user_id = ? AND account_id = ? AND subject_key = ? AND memory_id != ? LIMIT 1", (user_id, account_id, _key(c.subject), memory_id)).fetchone()
        if supersede: return Decision("SUPERSEDE", "Explicit correction retains prior version", memory_id)
        if disputed or c.assertion_status == "disputed": return Decision("DISPUTE", "Conflicting confirmed statements without clear correction", memory_id)
        if related and not rows: return Decision("MERGE", "Additional independently retained information", memory_id)
        return Decision("INSERT", "New evidence-linked memory", memory_id)

    def as_of(self, user_id: str, account_id: str, ts: datetime) -> tuple[dict, ...]:
        """Facts known and valid at ts; lifecycle is interpreted as of ts."""
        instant = _timestamp(ts)
        with self.store._connection() as conn:
            rows = conn.execute("SELECT * FROM memories WHERE user_id = ? AND account_id = ? AND recorded_at <= ? AND (valid_from IS NULL OR valid_from <= ?) ORDER BY recorded_at, memory_id", (user_id, account_id, instant, instant)).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                changed = item["changed_recorded_at"]
                if changed is not None and changed > instant:
                    item["valid_to"] = None
                    item["changed_recorded_at"] = None
                if item["lifecycle"] == "superseded":
                    if changed is not None and changed <= instant and item["valid_to"] <= instant:
                        continue
                    item["lifecycle"] = "active"
                elif item["lifecycle"] == "disputed" and changed and changed > instant:
                    item["lifecycle"] = "active"
                item["sources"] = [dict(r) for r in conn.execute("SELECT s.message_id, s.quote FROM memory_sources s JOIN messages m ON m.user_id = s.user_id AND m.message_id = s.message_id WHERE s.user_id = ? AND s.memory_id = ? AND m.timestamp <= ? ORDER BY s.message_id", (user_id, item["memory_id"], instant))]
                result.append(item)
            return tuple(result)


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS accounts (user_id TEXT NOT NULL, account_id TEXT NOT NULL, name TEXT NOT NULL, name_key TEXT NOT NULL, source_message_id INTEGER NOT NULL, quote TEXT NOT NULL, PRIMARY KEY(user_id, account_id), UNIQUE(user_id, name_key), FOREIGN KEY(user_id, source_message_id) REFERENCES messages(user_id, message_id))""",
    """CREATE TABLE IF NOT EXISTS account_aliases (user_id TEXT NOT NULL, account_id TEXT NOT NULL, alias TEXT NOT NULL, alias_key TEXT NOT NULL, source_message_id INTEGER NOT NULL, quote TEXT NOT NULL, PRIMARY KEY(user_id, alias_key), FOREIGN KEY(user_id, account_id) REFERENCES accounts(user_id, account_id), FOREIGN KEY(user_id, source_message_id) REFERENCES messages(user_id, message_id))""",
    """CREATE TABLE IF NOT EXISTS stakeholders (user_id TEXT NOT NULL, account_id TEXT NOT NULL, stakeholder_id TEXT NOT NULL, name TEXT NOT NULL, name_key TEXT NOT NULL, source_message_id INTEGER NOT NULL, quote TEXT NOT NULL, PRIMARY KEY(user_id, account_id, stakeholder_id), UNIQUE(user_id, account_id, name_key), FOREIGN KEY(user_id, account_id) REFERENCES accounts(user_id, account_id), FOREIGN KEY(user_id, source_message_id) REFERENCES messages(user_id, message_id))""",
    """CREATE TABLE IF NOT EXISTS memories (user_id TEXT NOT NULL, account_id TEXT NOT NULL, memory_id TEXT NOT NULL, stakeholder_id TEXT, subject TEXT NOT NULL, subject_key TEXT NOT NULL, memory_type TEXT NOT NULL, attribute TEXT NOT NULL, attribute_key TEXT NOT NULL, value TEXT NOT NULL, assertion_status TEXT NOT NULL CHECK(assertion_status IN ('confirmed','tentative','disputed')), recorded_at TEXT NOT NULL, effective_at TEXT, valid_from TEXT, valid_to TEXT, lifecycle TEXT NOT NULL CHECK(lifecycle IN ('active','superseded','disputed')), changed_recorded_at TEXT, scope TEXT NOT NULL CHECK(scope IN ('durable','temporary')), event_status TEXT CHECK(event_status IN ('planned','occurred','unknown')), PRIMARY KEY(user_id, memory_id), FOREIGN KEY(user_id, account_id) REFERENCES accounts(user_id, account_id), FOREIGN KEY(user_id, account_id, stakeholder_id) REFERENCES stakeholders(user_id, account_id, stakeholder_id))""",
    """CREATE TABLE IF NOT EXISTS memory_sources (user_id TEXT NOT NULL, memory_id TEXT NOT NULL, message_id INTEGER NOT NULL, quote TEXT NOT NULL, PRIMARY KEY(user_id, memory_id, message_id, quote), FOREIGN KEY(user_id, memory_id) REFERENCES memories(user_id, memory_id), FOREIGN KEY(user_id, message_id) REFERENCES messages(user_id, message_id))""",
    """CREATE TABLE IF NOT EXISTS memory_processing (user_id TEXT NOT NULL, message_id INTEGER NOT NULL, PRIMARY KEY(user_id, message_id), FOREIGN KEY(user_id, message_id) REFERENCES messages(user_id, message_id))""",
    """CREATE TABLE IF NOT EXISTS memory_decisions (user_id TEXT NOT NULL, message_id INTEGER NOT NULL, ordinal INTEGER NOT NULL, action TEXT NOT NULL, reason TEXT NOT NULL, memory_id TEXT, PRIMARY KEY(user_id, message_id, ordinal), FOREIGN KEY(user_id, message_id) REFERENCES memory_processing(user_id, message_id), FOREIGN KEY(user_id, memory_id) REFERENCES memories(user_id, memory_id))""",
    "CREATE INDEX IF NOT EXISTS idx_memory_lookup ON memories(user_id, account_id, subject_key, attribute_key, memory_type, scope)",
    "CREATE INDEX IF NOT EXISTS idx_memory_time ON memories(user_id, account_id, recorded_at, valid_from)",
)
