import inspect
from dataclasses import fields
from datetime import datetime

import pytest

from pilot.assistant import Assistant, Reply
from pilot.config import Config


def test_public_interface_and_imports():
    assert [field.name for field in fields(Reply)] == ["text", "input_tokens"]
    assert list(inspect.signature(Assistant.__init__).parameters) == ["self", "data_dir", "config"]
    assert list(inspect.signature(Assistant.start_session).parameters) == ["self", "user_id", "session_id", "ts"]
    assert list(inspect.signature(Assistant.chat).parameters) == ["self", "user_id", "session_id", "message", "ts"]
    assert list(inspect.signature(Assistant.end_session).parameters) == ["self", "user_id", "session_id", "ts"]
    assert Config.__required_keys__ == {"model", "api_key_env"}
    assert Reply("hello", 2).input_tokens == 2


def test_chat_fails_explicitly(tmp_path):
    assistant = Assistant(str(tmp_path), {"model": "example", "api_key_env": "EXAMPLE_KEY"})
    assistant.start_session("u", "s", datetime.min)
    with pytest.raises(NotImplementedError):
        assistant.chat("u", "s", "hello", datetime.min)
    assistant.end_session("u", "s", datetime.min)
