from decimal import Decimal
from types import SimpleNamespace as NS
from unittest.mock import Mock

import openai
import httpx2
import pytest
from pydantic import BaseModel

from pilot.llm.client import (ConfigurationError, CredentialsError, CountError, InvalidResponseError,
    IncompleteResponseError, LLMConfig, NetworkError, Pricing, ProviderError, RefusalError,
    ResponsesClient, TokenBudgetError)
from pilot.telemetry import Telemetry


class Answer(BaseModel):
    answer: str


def response(text='{"answer":"yes"}', inp=20, out=5, cached=3, status="completed", output=None):
    return NS(usage=NS(input_tokens=inp, output_tokens=out, input_tokens_details=NS(cached_tokens=cached)),
              status=status, output=output if output is not None else [], output_text=text)


@pytest.fixture
def setup(tmp_path):
    count = Mock(return_value=NS(input_tokens=20))
    create = Mock(return_value=response())
    provider = NS(responses=NS(input_tokens=NS(count=count), create=create))
    cfg = LLMConfig("test-model", "TEST_KEY", max_retries=1, backoff_seconds=0,
                    pricing=Pricing(Decimal("2"), Decimal("1"), Decimal("4")))
    c = ResponsesClient(str(tmp_path), cfg, client=provider, sleep=lambda _: None)
    return c, count, create, tmp_path


def test_config_credentials(monkeypatch, tmp_path):
    with pytest.raises(ConfigurationError): LLMConfig("", "KEY")
    with pytest.raises(ConfigurationError): LLMConfig("model", "KEY", max_retries=-1)
    with pytest.raises(ConfigurationError): Pricing(-1, 0, 0)
    monkeypatch.delenv("DOES_NOT_EXIST_TEST", raising=False)
    with pytest.raises(CredentialsError): ResponsesClient(str(tmp_path), LLMConfig("m", "DOES_NOT_EXIST_TEST"))


def test_text_and_cost_and_telemetry_restart(setup):
    client, count, create, path = setup
    result = client.generate_text("system", [{"role": "user", "content": "private"}])
    assert result.input_tokens == 20 and result.output_tokens == 5
    count_args, generation_args = count.call_args.kwargs, create.call_args.kwargs
    for key in ("model", "instructions", "input", "truncation", "timeout"):
        assert count_args[key] == generation_args[key]
    assert generation_args["store"] is False
    ops = Telemetry(str(path)).operations()
    assert [o.purpose for o in ops] == ["token_counting", "generation"]
    assert ops[0].usage_source == "preflight" and ops[0].estimated_cost is None
    assert ops[1].estimated_cost == "0.000057" and ops[1].usage_source == "provider"
    assert "private" not in repr(ops)


def test_structured_payload_identical_and_helper_unlimited(setup):
    client, count, create, _ = setup
    count.return_value = NS(input_tokens=9000)
    create.return_value = response(inp=9000)
    result = client.generate_structured("x", [{"role": "user", "content": "y"}], Answer, purpose="extraction")
    assert result.value.answer == "yes"
    assert count.call_args.kwargs["text"] == create.call_args.kwargs["text"]
    assert client.telemetry.operations()[-1].purpose == "extraction"


def test_invalid_structured_response_and_refusal_and_incomplete(setup):
    c, _, create, _ = setup
    create.return_value = response(text='{"answer":3}')
    with pytest.raises(InvalidResponseError): c.generate_structured("x", [{"role":"user", "content":"x"}], Answer, purpose="query_analysis")
    create.return_value = response(output=[NS(content=[NS(type="refusal")])])
    with pytest.raises(RefusalError): c.generate_text("x", [{"role":"user", "content":"x"}])
    create.return_value = response(status="incomplete")
    with pytest.raises(IncompleteResponseError): c.generate_text("x", [{"role":"user", "content":"x"}])
    assert not c.telemetry.operations()[-1].success


def test_budget_boundary_and_provider_overrun(setup):
    c, count, create, _ = setup
    count.return_value = NS(input_tokens=8000)
    create.return_value = response(inp=8000)
    assert c.generate_text("x", [{"role":"user", "content":"x"}]).input_tokens == 8000
    count.return_value = NS(input_tokens=8001)
    with pytest.raises(TokenBudgetError): c.generate_text("x", [{"role":"user", "content":"x"}])
    assert create.call_count == 1
    count.return_value = NS(input_tokens=7999)
    create.return_value = response(inp=8001)
    with pytest.raises(TokenBudgetError): c.generate_text("x", [{"role":"user", "content":"x"}])
    assert c.telemetry.operations()[-1].input_tokens == 8001
    assert not c.telemetry.operations()[-1].success


def test_count_failure_and_retry_limits(setup):
    c, count, create, _ = setup
    count.side_effect = openai.APIConnectionError(request=httpx2.Request("POST", "https://api.openai.com/v1/responses"))
    with pytest.raises(CountError): c.generate_text("x", [{"role":"user", "content":"x"}])
    assert count.call_count == 2 and create.call_count == 0
    assert c.telemetry.operations()[-1].retries == 1


def test_generation_retry_and_nonretryable(setup):
    c, count, create, _ = setup
    create.side_effect = [openai.APIConnectionError(request=httpx2.Request("POST", "https://api.openai.com/v1/responses")), response()]
    c.generate_text("x", [{"role":"user", "content":"x"}])
    assert create.call_count == 2 and c.telemetry.operations()[-1].retries == 1
    create.reset_mock()
    create.side_effect = openai.APIError("bad", request=httpx2.Request("POST", "https://api.openai.com/v1/responses"), body=None)
    with pytest.raises(ProviderError): c.generate_text("x", [{"role":"user", "content":"x"}])
    assert create.call_count == 1


def test_missing_usage_yields_failure_unknown_cost(setup):
    c, _, create, _ = setup
    create.return_value = response(inp=None)
    with pytest.raises(InvalidResponseError): c.generate_text("x", [{"role":"user", "content":"x"}])
    assert c.telemetry.operations()[-1].estimated_cost is None


def test_mismatch_below_limit_reports_actual(setup):
    c, _, create, _ = setup
    create.return_value = response(inp=22)
    result = c.generate_text("x", [{"role":"user", "content":"x"}])
    assert result.preflight_input_tokens == 20 and result.input_tokens == 22


@pytest.mark.live
def test_live_requires_explicit_opt_in(tmp_path):
    import os
    if os.environ.get("PILOT_LIVE_TEST") != "1":
        pytest.skip("Set PILOT_LIVE_TEST=1, PILOT_LIVE_MODEL and OPENAI_API_KEY for a paid API test")
    from dotenv import load_dotenv
    load_dotenv(override=False)
    model = os.environ.get("PILOT_MODEL") or os.environ["PILOT_LIVE_MODEL"]
    c = ResponsesClient(str(tmp_path), LLMConfig(model, "OPENAI_API_KEY", max_retries=0))
    result = c.generate_text("Reply briefly.", [{"role":"user", "content":"Say hello."}])
    assert result.text and result.preflight_input_tokens == result.input_tokens


def test_rate_limit_retries_are_bounded(setup):
    c, _, create, _ = setup
    request = httpx2.Request("POST", "https://api.openai.com/v1/responses")
    reply = httpx2.Response(429, request=request)
    create.side_effect = openai.RateLimitError("limited", response=reply, body=None)
    from pilot.llm.client import RateLimitError
    with pytest.raises(RateLimitError):
        c.generate_text("x", [{"role":"user", "content":"x"}])
    assert create.call_count == 2
    assert c.telemetry.operations()[-1].retries == 1


def test_invalid_count_fails_closed_and_missing_cached_cost_unknown(setup):
    c, count, create, _ = setup
    count.return_value = NS(input_tokens=None)
    with pytest.raises(CountError):
        c.generate_text("x", [{"role":"user", "content":"x"}])
    assert not create.called
    count.return_value = NS(input_tokens=20)
    create.return_value = response(cached=None)
    c.generate_text("x", [{"role":"user", "content":"x"}])
    assert c.telemetry.operations()[-1].estimated_cost is None


@pytest.mark.parametrize("body", [
    {"code": "insufficient_quota"},
    {"error": {"type": "billing_hard_limit_reached"}},
    {"error": {"message": "Your credit balance is exhausted"}},
])
def test_quota_and_billing_errors_are_not_retried(setup, body):
    c, _, create, _ = setup
    request = httpx2.Request("POST", "https://api.openai.com/v1/responses")
    reply = httpx2.Response(429, request=request)
    create.side_effect = openai.RateLimitError("unavailable", response=reply, body=body)
    from pilot.llm.client import RateLimitError
    with pytest.raises(RateLimitError):
        c.generate_text("x", [{"role": "user", "content": "x"}])
    assert create.call_count == 1
    assert c.telemetry.operations()[-1].retries == 0


def test_incomplete_reason_and_usage_survive_restart(setup):
    c, _, create, path = setup
    result = response(inp=120, out=512, cached=0, status='incomplete')
    result.incomplete_details = NS(reason='max_output_tokens')
    result.usage.output_tokens_details = NS(reasoning_tokens=101)
    create.return_value = result
    with pytest.raises(IncompleteResponseError) as err:
        c.generate_text('system', [{'role':'user','content':'private'}])
    assert err.value.reason == 'max_output_tokens'
    op = Telemetry(str(path)).operations()[-1]
    assert not op.success and op.incomplete_reason == 'max_output_tokens'
    assert (op.input_tokens, op.output_tokens, op.cached_input_tokens, op.reasoning_tokens) == (120, 512, 0, 101)
    assert 'private' not in repr(op)


def test_incomplete_unknown_reason_does_not_log_provider_content(setup):
    c, _, create, _ = setup
    result = response(status='incomplete')
    result.incomplete_details = NS(reason='untrusted private data')
    create.return_value = result
    with pytest.raises(IncompleteResponseError) as err:
        c.generate_text('system', [{'role':'user','content':'private'}])
    assert err.value.reason == 'other'
    assert c.telemetry.operations()[-1].incomplete_reason == 'other'


def test_reply_and_helper_output_limits_are_independent(setup):
    c, _, create, _ = setup
    c.generate_text('x', [{'role':'user','content':'x'}])
    assert create.call_args.kwargs['max_output_tokens'] == 1024
    c.generate_structured('x', [{'role':'user','content':'x'}], Answer, purpose='extraction')
    assert create.call_args.kwargs['max_output_tokens'] == 512
    c.generate_structured('x', [{'role':'user','content':'x'}], Answer, purpose='evaluation')
    assert create.call_args.kwargs['max_output_tokens'] == 512


def test_legacy_telemetry_migrates_without_losing_rows(tmp_path):
    import sqlite3
    with sqlite3.connect(tmp_path / 'telemetry.sqlite3') as db:
        db.execute('CREATE TABLE operations (id INTEGER PRIMARY KEY, model TEXT NOT NULL, purpose TEXT NOT NULL, input_tokens INTEGER, output_tokens INTEGER, cached_input_tokens INTEGER, duration_seconds REAL NOT NULL, success INTEGER NOT NULL, estimated_cost TEXT, retries INTEGER NOT NULL, usage_source TEXT)')
        db.execute("INSERT INTO operations VALUES (1, 'model', 'generation', 20, 5, 0, 1.0, 0, NULL, 0, 'provider')")
    items = Telemetry(str(tmp_path)).operations()
    assert len(items) == 1 and items[0].input_tokens == 20 and items[0].incomplete_reason is None


def test_response_style_is_shared_across_both_context_modes():
    from baseline.assistant import INSTRUCTIONS as baseline
    from pilot.context.history import INSTRUCTIONS as full_history
    from pilot.context.builder import INSTRUCTIONS as retrieval
    from pilot.response_style import RESPONSE_STYLE
    assert all(RESPONSE_STYLE in prompt for prompt in (baseline, full_history, retrieval))
