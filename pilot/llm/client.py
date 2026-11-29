"""OpenAI Responses integration with explicit preflight and usage accounting."""
from __future__ import annotations

from copy import deepcopy
from contextvars import ContextVar
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import os
import time
from typing import Any, Callable, Literal, TypeVar

import openai
from openai import OpenAI
from openai.lib._pydantic import to_strict_json_schema
from pydantic import BaseModel, ValidationError

from pilot.telemetry import Operation, Telemetry

_operation_guard = ContextVar("pilot_operation_guard", default=None)


@contextmanager
def operation_guard(guard):
    """Scope an optional per-attempt evaluation spending guard to this context."""
    token = _operation_guard.set(guard)
    try:
        yield
    finally:
        _operation_guard.reset(token)


MAX_REPLY_INPUT_TOKENS = 8000
HelperPurpose = Literal["extraction", "query_analysis", "evaluation"]
T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Base error; messages never contain provider request or response contents."""


class ConfigurationError(LLMError): pass
class CredentialsError(ConfigurationError): pass
class ProviderError(LLMError): pass
class RateLimitError(ProviderError): pass
class NetworkError(ProviderError): pass
class CountError(ProviderError): pass
class InvalidResponseError(LLMError): pass
class RefusalError(LLMError): pass
class IncompleteResponseError(LLMError):
    def __init__(self, reason: str | None):
        super().__init__("Provider response was incomplete")
        self.reason = reason

class TokenBudgetError(LLMError): pass


@dataclass(frozen=True)
class Pricing:
    """Rates in currency units per million tokens; currency is caller-defined."""
    input: Decimal
    cached_input: Decimal
    output: Decimal

    def __post_init__(self) -> None:
        for name in ("input", "cached_input", "output"):
            try:
                value = Decimal(str(getattr(self, name)))
            except (InvalidOperation, ValueError) as exc:
                raise ConfigurationError("Invalid pricing") from exc
            if not value.is_finite() or value < 0:
                raise ConfigurationError("Invalid pricing")
            object.__setattr__(self, name, value)


@dataclass(frozen=True)
class LLMConfig:
    model: str
    api_key_env: str
    max_output_tokens: int = 1024
    timeout_seconds: float = 30.0
    max_retries: int = 2
    backoff_seconds: float = 0.5
    pricing: Pricing | None = None
    helper_max_output_tokens: int = 512

    def __post_init__(self) -> None:
        import math
        if not isinstance(self.model, str) or not self.model.strip() or not isinstance(self.api_key_env, str) or not self.api_key_env.strip():
            raise ConfigurationError("model and api_key_env are required")
        if type(self.max_output_tokens) is not int or self.max_output_tokens < 1:
            raise ConfigurationError("max_output_tokens must be positive")
        if type(self.helper_max_output_tokens) is not int or self.helper_max_output_tokens < 1:
            raise ConfigurationError("helper_max_output_tokens must be positive")
        if type(self.max_retries) is not int or not 0 <= self.max_retries <= 5:
            raise ConfigurationError("max_retries must be between 0 and 5")
        if not isinstance(self.timeout_seconds, (int, float)) or not math.isfinite(self.timeout_seconds) or self.timeout_seconds <= 0:
            raise ConfigurationError("timeout_seconds must be finite and positive")
        if not isinstance(self.backoff_seconds, (int, float)) or not math.isfinite(self.backoff_seconds) or self.backoff_seconds < 0:
            raise ConfigurationError("backoff_seconds must be finite and non-negative")
        if self.pricing is not None and not isinstance(self.pricing, Pricing):
            raise ConfigurationError("pricing must be a Pricing instance")


@dataclass(frozen=True)
class Result:
    text: str
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int | None
    preflight_input_tokens: int


@dataclass(frozen=True)
class StructuredResult:
    value: BaseModel
    usage: Result


def _cost(pricing: Pricing | None, inp: int | None, out: int | None, cached: int | None) -> str | None:
    if pricing is None or inp is None or out is None or cached is None or cached > inp:
        return None
    return str(((inp - cached) * pricing.input + cached * pricing.cached_input + out * pricing.output) / Decimal(1_000_000))


def _is_quota_or_billing_error(error: openai.RateLimitError) -> bool:
    """Recognize explicit non-transient quota/billing signals without logging them."""
    signals = [getattr(error, "code", None), getattr(error, "type", None)]
    body = getattr(error, "body", None)
    if isinstance(body, dict):
        nested = body.get("error")
        for item in (body, nested):
            if isinstance(item, dict):
                signals.extend((item.get("code"), item.get("type"), item.get("message")))
    return any(isinstance(value, str) and any(word in value.casefold() for word in ("quota", "billing", "credit balance", "credit_balance")) for value in signals)


class ResponsesClient:
    def __init__(self, data_dir: str, config: LLMConfig, *, client: Any = None, sleep: Callable[[float], None] = time.sleep) -> None:
        if not isinstance(config, LLMConfig):
            raise ConfigurationError("config must be LLMConfig")
        self.config = config
        if client is None:
            key = os.environ.get(config.api_key_env)
            if not key:
                raise CredentialsError("Configured API key environment variable is missing")
            client = OpenAI(api_key=key, max_retries=0, timeout=config.timeout_seconds)
        self.client = client
        self.telemetry = Telemetry(data_dir)
        self.sleep = sleep

    def _request(self, fn: Callable[..., Any], params: dict[str, Any], purpose: str) -> tuple[Any, int]:
        started = time.monotonic()
        retries = 0
        try:
            while True:
                try:
                    guard = _operation_guard.get()
                    if guard is not None:
                        guard.before(self.config, purpose, params)
                    value = fn(**deepcopy(params), timeout=self.config.timeout_seconds)
                    if guard is not None:
                        guard.after(self.config, purpose, params, value)
                    return value, retries
                except (openai.RateLimitError, openai.APIConnectionError, openai.InternalServerError) as exc:
                    if isinstance(exc, openai.RateLimitError) and _is_quota_or_billing_error(exc):
                        raise RateLimitError("Provider quota or billing limit") from exc
                    if retries >= self.config.max_retries:
                        if isinstance(exc, openai.RateLimitError):
                            raise RateLimitError("Provider rate limit") from exc
                        if isinstance(exc, openai.APIConnectionError):
                            raise NetworkError("Provider connection or timeout failure") from exc
                        raise ProviderError("Provider service failure") from exc
                    self.sleep(self.config.backoff_seconds * (2 ** retries))
                    retries += 1
                except openai.APIError as exc:
                    raise ProviderError("Provider request failed") from exc
        except Exception:
            self.telemetry.record(Operation(self.config.model, purpose, None, None, None, time.monotonic() - started, False, None, retries, None))
            raise

    def _preflight(self, request: dict[str, Any]) -> int:
        started = time.monotonic()
        try:
            result, retries = self._request(self.client.responses.input_tokens.count, request, "token_counting")
            count = result.input_tokens
            if type(count) is not int or count < 0:
                raise CountError("Provider returned an invalid token count")
        except (ProviderError, AttributeError, TypeError, CountError) as exc:
            if not isinstance(exc, ProviderError):
                self.telemetry.record(Operation(self.config.model, "token_counting", None, None, None, time.monotonic() - started, False, None, 0, None))
            raise CountError("Input token counting failed") from exc
        self.telemetry.record(Operation(self.config.model, "token_counting", count, None, None, time.monotonic() - started, True, None, retries, "preflight"))
        return count

    def _text_request(self, instructions: str, messages: list[dict[str, str]]) -> dict[str, Any]:
        if not isinstance(instructions, str) or not isinstance(messages, list) or not messages:
            raise ConfigurationError("instructions and non-empty messages are required")
        if any(not isinstance(m, dict) or set(m) != {"role", "content"} or m["role"] not in ("user", "assistant", "system", "developer") or not isinstance(m["content"], str) for m in messages):
            raise ConfigurationError("Each message requires a supported role and text content")
        return {"model": self.config.model, "instructions": instructions, "input": deepcopy(messages), "truncation": "disabled"}

    def count_text_input(self, instructions: str, messages: list[dict[str, str]]) -> int:
        """Count exactly the input-bearing fields used by text generation."""
        return self._preflight(self._text_request(instructions, messages))

    def _generate(self, instructions: str, messages: list[dict[str, str]], purpose: str, schema: type[BaseModel] | None) -> tuple[Result, BaseModel | None]:
        request = self._text_request(instructions, messages)
        if schema is not None:
            if not isinstance(schema, type) or not issubclass(schema, BaseModel):
                raise ConfigurationError("schema must be a Pydantic model")
            request["text"] = {"format": {"type": "json_schema", "name": schema.__name__, "strict": True, "schema": to_strict_json_schema(schema)}}
        count = self._preflight(request)
        if purpose == "generation" and count > MAX_REPLY_INPUT_TOKENS:
            raise TokenBudgetError("Input exceeds 8000 tokens")
        generation = {**request, "max_output_tokens": self.config.max_output_tokens if purpose == "generation" else self.config.helper_max_output_tokens, "store": False}
        started = time.monotonic()
        response, retries = self._request(self.client.responses.create, generation, purpose)
        inp = out = cached = reasoning_tokens = incomplete_reason = None
        success = False
        try:
            usage = getattr(response, "usage", None)
            inp, out = getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None)
            details = getattr(usage, "input_tokens_details", None)
            cached = getattr(details, "cached_tokens", None)
            reason_details = getattr(usage, "output_tokens_details", None)
            candidate_reasoning = getattr(reason_details, "reasoning_tokens", None)
            reasoning_tokens = candidate_reasoning if type(candidate_reasoning) is int and candidate_reasoning >= 0 else None
            if response.status != "completed":
                raw_reason = getattr(getattr(response, "incomplete_details", None), "reason", None)
                incomplete_reason = raw_reason if raw_reason in ("max_output_tokens", "max_messages", "content_filter", "steered") else ("other" if raw_reason is not None else None)
                raise IncompleteResponseError(incomplete_reason)
            if type(inp) is not int or inp < 0 or type(out) is not int or out < 0:
                raise InvalidResponseError("Provider usage unavailable or invalid")
            if cached is not None and (type(cached) is not int or not 0 <= cached <= inp):
                raise InvalidResponseError("Invalid cached usage")
            if purpose == "generation" and inp > MAX_REPLY_INPUT_TOKENS:
                raise TokenBudgetError("Provider reported an input budget violation")
            for item in response.output:
                for part in getattr(item, "content", []):
                    if getattr(part, "type", None) == "refusal":
                        raise RefusalError("Provider refused the request")
            text = response.output_text
            if not isinstance(text, str) or not text:
                raise InvalidResponseError("Provider returned no text")
            value = None
            if schema is not None:
                try:
                    value = schema.model_validate_json(text)
                except (ValidationError, ValueError) as exc:
                    raise InvalidResponseError("Structured output failed validation") from exc
            result = Result(text, inp, out, cached, count)
            success = True
            return result, value
        except AttributeError as exc:
            raise InvalidResponseError("Provider response missing required fields") from exc
        finally:
            self.telemetry.record(Operation(self.config.model, purpose, inp, out, cached, time.monotonic() - started, success, _cost(self.config.pricing, inp, out, cached), retries, "provider" if inp is not None else None, incomplete_reason, reasoning_tokens))

    def generate_text(self, instructions: str, messages: list[dict[str, str]]) -> Result:
        return self._generate(instructions, messages, "generation", None)[0]

    def generate_structured(self, instructions: str, messages: list[dict[str, str]], schema: type[T], *, purpose: HelperPurpose) -> StructuredResult:
        if purpose not in ("extraction", "query_analysis", "evaluation"):
            raise ConfigurationError("Invalid helper purpose")
        result, value = self._generate(instructions, messages, purpose, schema)
        assert value is not None
        return StructuredResult(value, result)
