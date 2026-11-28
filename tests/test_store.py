import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pilot.assistant import Assistant
from pilot.memory.store import MemoryStore

T = datetime(2026, 3, 2, 9, 10)


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = MemoryStore(self.tmp.name)

    def start(self, user="u", session="s"):
        self.store.start_session(user, session, T)

    def test_initialisation_and_repeated_initialisation(self):
        self.assertTrue((Path(self.tmp.name) / "pilot.sqlite3").is_file())
        self.start()
        mid = self.store.add_message("u", "s", "user", "original", T)
        other = MemoryStore(self.tmp.name)
        self.assertEqual(other.session_history("u", "s")[0].message_id, mid)
        with other._connection() as conn:
            self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = ?", ("table",))}
            self.assertTrue({"users", "sessions", "messages"} <= names)

    def test_reopen_and_abandoned_session(self):
        self.start()
        self.store.add_message("u", "s", "user", "still here", T)
        self.store = MemoryStore(self.tmp.name)
        self.assertEqual(self.store.session_history("u", "s")[0].content, "still here")
        self.assertEqual(self.store.unprocessed_messages("u")[0].content, "still here")

    def test_user_isolation_identical_session_ids_and_status(self):
        self.start("a")
        self.start("b")
        a = self.store.add_message("a", "s", "user", "A", T)
        b = self.store.add_message("b", "s", "user", "B", T)
        self.assertEqual([m.content for m in self.store.session_history("a", "s")], ["A"])
        self.assertEqual([m.content for m in self.store.recent_history("b", 5)], ["B"])
        with self.assertRaises(ValueError):
            self.store.update_processing_status("a", b, "processed")
        self.store.update_processing_status("a", a, "processed")
        self.assertEqual(self.store.unprocessed_messages("a"), [])
        self.assertEqual(len(self.store.unprocessed_messages("b")), 1)

    def test_reject_invalid_associations(self):
        self.start("a", "only-a")
        self.start("b", "only-b")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.add_message("b", "only-a", "user", "bad", T)
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.create_session("missing", "s", T)
        with self.assertRaises(ValueError):
            self.store.end_session("b", "only-a", T)
        self.assertEqual(self.store.recent_history("b", 10), [])

    def test_ordering_multiple_sessions_duplicates_and_timezones(self):
        self.start("u", "s1")
        self.start("u", "s2")
        self.store.add_message("u", "s1", "user", "same", T + timedelta(minutes=1))
        self.store.add_message("u", "s2", "assistant", "earlier", T)
        self.store.add_message("u", "s1", "user", "same", T.replace(tzinfo=timezone(timedelta(hours=2))) + timedelta(hours=2, minutes=1))
        self.assertEqual([m.content for m in self.store.session_history("u", "s1")], ["same", "same"])
        self.assertEqual([m.content for m in self.store.recent_history("u", 3)], ["same", "same", "earlier"])
        self.assertEqual([m.message_id for m in self.store.session_history("u", "s1")], [1, 3])
        self.assertEqual(self.store.recent_history("u", 0), [])
        with self.assertRaises(ValueError):
            self.store.recent_history("u", -1)
        self.assertEqual(len(self.store.unprocessed_messages("u")), 2)

    def test_transaction_rolls_back_on_failure(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.store._connection() as conn:
                conn.execute("INSERT INTO users(user_id) VALUES (?)", ("rolled-back",))
                conn.execute("INSERT INTO sessions(user_id, session_id, started_at) VALUES (?, ?, ?)", ("missing", "s", "x"))
        with self.store._connection() as conn:
            self.assertIsNone(conn.execute("SELECT user_id FROM users WHERE user_id = ?", ("rolled-back",)).fetchone())

    def test_lifecycle_retries_and_assistant_restart(self):
        a = Assistant(self.tmp.name)
        a.start_session("u", "s", T)
        a.start_session("u", "s", T)
        self.store.add_message("u", "s", "user", "saved", T)
        with self.assertRaises(ValueError):
            a.start_session("u", "s", T + timedelta(seconds=1))
        a = Assistant(self.tmp.name)
        a.end_session("u", "s", T + timedelta(minutes=1))
        a.end_session("u", "s", T + timedelta(minutes=1))
        with self.assertRaises(ValueError):
            a.end_session("u", "s", T + timedelta(minutes=2))
        with self.assertRaises(ValueError):
            a.start_session("u", "s", T)
        self.assertEqual(self.store.session_history("u", "s")[0].content, "saved")
        with self.assertRaises(NotImplementedError):
            a.chat("u", "s", "x", T)

    def test_injection_is_literal(self):
        injection = "u' OR 1=1 --"
        self.start("other")
        self.start(injection)
        self.store.add_message("other", "s", "user", "secret", T)
        self.store.add_message(injection, "s", "user", "'; DROP TABLE users; --", T)
        self.assertEqual([m.content for m in self.store.recent_history(injection, 10)], ["'; DROP TABLE users; --"])
        self.assertEqual(self.store.session_history("u' OR 1=1 --", "missing"), [])
        self.assertEqual(len(self.store.recent_history("other", 10)), 1)

    def test_data_directories_are_independent(self):
        self.start()
        self.store.add_message("u", "s", "user", "one", T)
        with tempfile.TemporaryDirectory() as path:
            other = MemoryStore(path)
            other.start_session("u", "s", T)
            self.assertEqual(other.session_history("u", "s"), [])
            other.add_message("u", "s", "user", "two", T)
        self.assertEqual(self.store.session_history("u", "s")[0].content, "one")


if __name__ == "__main__":
    unittest.main()
