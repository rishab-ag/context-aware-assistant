import inspect
import json
import sqlite3
from dataclasses import fields
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from baseline.assistant import Assistant, INSTRUCTIONS, Reply
from pilot.assistant import Assistant as Pilot
from pilot.llm.client import ConfigurationError, CountError, ResponsesClient, TokenBudgetError

T = datetime(2026, 1, 1, tzinfo=timezone.utc)
CONFIG = {"model": "mock-model", "api_key_env": "TEST_KEY", "max_output_tokens": 300,
          "timeout_seconds": 11, "max_retries": 0, "backoff_seconds": 0,
          "pricing": {"input": "2", "cached_input": "1", "output": "4"}}


class Provider:
    def __init__(self):
        self.count = Mock(side_effect=lambda **kw: NS(input_tokens=100 + 1800 * (len(kw["input"]) - 1)))
        self.create = Mock(side_effect=lambda **kw: NS(usage=NS(input_tokens=7777, output_tokens=5, input_tokens_details=NS(cached_tokens=0)), status="completed", output=[], output_text="I do not know."))
        self.responses = NS(input_tokens=NS(count=self.count), create=self.create)


@pytest.fixture
def env(tmp_path, monkeypatch):
    provider = Provider()
    monkeypatch.setattr("baseline.assistant.ResponsesClient", lambda path, config: ResponsesClient(path, config, client=provider, sleep=lambda _: None))
    def make(): return Assistant(str(tmp_path), CONFIG)
    return make, provider, tmp_path


def test_public_interface():
    for method in ("__init__", "start_session", "chat", "end_session"):
        assert list(inspect.signature(getattr(Assistant, method)).parameters) == list(inspect.signature(getattr(Pilot, method)).parameters)
    assert [f.name for f in fields(Reply)] == ["text", "input_tokens"]


def test_cross_session_restart_abandoned_and_isolation(env):
    make, provider, _ = env
    a = make(); a.start_session("u", "one", T); a.start_session("v", "one", T)
    a._store.add_message("u", "one", "user", "Earlier user", T)
    a._store.add_message("u", "one", "assistant", "Earlier reply", T)
    a._store.add_message("v", "one", "user", "private other user", T)
    a = make(); a.start_session("u", "two", T + timedelta(days=1))
    reply = a.chat("u", "two", "Current", T + timedelta(days=1))
    request = provider.create.call_args.kwargs
    assert [m["role"] for m in request["input"]] == ["user", "assistant", "user"]
    assert json.loads(request["input"][0]["content"])["content"] == "Earlier user"
    assert json.loads(request["input"][1]["content"])["content"] == "Earlier reply"
    assert request["input"][-1]["content"] == "Current" and "private other user" not in str(request)
    assert reply.text == "I do not know." and reply.input_tokens == 7777
    assert not any(o.purpose == "extraction" for o in a._telemetry.operations())
    assert "do not invent" in INSTRUCTIONS and "acknowledge missing information" in INSTRUCTIONS


def test_newest_prefix_exact_boundary_and_time_order(env):
    make, provider, _ = env; a = make(); a.start_session("u", "s", T)
    for i in range(6):
        a._store.add_message("u", "s", "user" if i % 2 == 0 else "assistant", f"turn {i}", T + timedelta(seconds=i))
    provider.count.side_effect = lambda **kw: NS(input_tokens=100 + 1975 * (len(kw["input"]) - 1))
    a.chat("u", "s", "now", T + timedelta(seconds=10))
    req = provider.create.call_args.kwargs
    historic = req["input"][:-1]
    assert [json.loads(x["content"])["content"] for x in historic] == ["turn 2", "turn 3", "turn 4", "turn 5"]
    assert json.loads(historic[0]["content"])["timestamp"] == (T + timedelta(seconds=2)).isoformat(timespec="microseconds")
    assert req["input"][-1]["content"] == "now"
    assert provider.count.call_args.kwargs["input"] == req["input"]
    assert 100 + 1975 * len(historic) == 8000


def test_duplicate_content_not_duplicated_as_current_and_future_excluded(env):
    make, provider, _ = env; a = make(); a.start_session("u", "s", T)
    a._store.add_message("u", "s", "user", "same", T)
    a._store.add_message("u", "s", "user", "future secret", T + timedelta(days=2))
    a.chat("u", "s", "same", T + timedelta(days=1))
    messages = provider.create.call_args.kwargs["input"]
    assert len(messages) == 2 and json.loads(messages[0]["content"])["content"] == messages[1]["content"] == "same"
    assert "future secret" not in str(messages)


def test_oversize_and_count_failure_no_generation(env):
    make, provider, _ = env; a = make(); a.start_session("u", "s", T)
    provider.count.return_value = NS(input_tokens=8001); provider.count.side_effect = None
    with pytest.raises(TokenBudgetError): a.chat("u", "s", "large", T)
    assert provider.create.call_count == 0 and a._store.session_history("u", "s")[0].content == "large"
    with sqlite3.connect(a._telemetry.path) as db:
        assert db.execute("SELECT COUNT(*) FROM budget_violations").fetchone()[0] == 1
    provider.count.side_effect = CountError("failed")
    with pytest.raises(CountError): a.chat("u", "s", "again", T)
    assert provider.create.call_count == 0


def test_provider_failure_and_usage_telemetry(env):
    make, provider, _ = env; a = make(); a.start_session("u", "s", T)
    provider.create.return_value = NS(usage=NS(input_tokens=8001, output_tokens=4, input_tokens_details=NS(cached_tokens=0)), status="completed", output=[], output_text="x")
    provider.create.side_effect = None
    with pytest.raises(TokenBudgetError): a.chat("u", "s", "hello", T)
    assert [m.role for m in a._store.session_history("u", "s")] == ["user"]
    operation = a._telemetry.operations()[-1]
    assert operation.purpose == "generation" and operation.input_tokens == 8001 and not operation.success
    assert operation.estimated_cost is not None
    with sqlite3.connect(a._telemetry.path) as db:
        assert db.execute("SELECT success FROM chat_metrics").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM budget_violations").fetchone()[0] == 1


def test_independent_state_same_directory_and_config(env):
    make, _, path = env; baseline = make(); proposed = Pilot(str(path), CONFIG)
    assert baseline._config == proposed._config
    assert baseline._store.path != proposed._store.path and baseline._telemetry.path != proposed._telemetry.path
    baseline.start_session("u", "s", T)
    baseline._store.add_message("u", "s", "user", "baseline only", T)
    proposed.start_session("u", "s", T)
    assert proposed._store.session_history("u", "s") == []
    with sqlite3.connect(baseline._store.path) as db:
        names = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "memories" not in names and "accounts" not in names


def test_invalid_config_and_lifecycle(env):
    make, _, path = env
    with pytest.raises(ConfigurationError): Assistant(str(path), {"model": "", "api_key_env": "KEY"})
    a = make(); a.start_session("u", "s", T); a.end_session("u", "s", T)
    with pytest.raises(ValueError): a.chat("u", "s", "too late", T)
