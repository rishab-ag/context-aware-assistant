"""Shared assistant configuration; no credentials are read at import time."""
from typing import TypedDict
import os

from dotenv import load_dotenv
from pilot.llm.client import ConfigurationError, LLMConfig, Pricing


class Config(TypedDict):
    model: str
    api_key_env: str


def parse_config(config: dict | None) -> LLMConfig | None:
    if config is not None and not isinstance(config, dict):
        raise ConfigurationError("config must be a dictionary")
    if config is None:
        return None
    try:
        pricing = config.get("pricing")
        if isinstance(pricing, dict):
            pricing = Pricing(**pricing)
        return LLMConfig(model=config.get("model"), api_key_env=config.get("api_key_env"),
                         max_output_tokens=config.get("max_output_tokens", 1024),
                         helper_max_output_tokens=config.get("helper_max_output_tokens", 512),
                         timeout_seconds=config.get("timeout_seconds", 30),
                         max_retries=config.get("max_retries", 2),
                         backoff_seconds=config.get("backoff_seconds", 0.5), pricing=pricing)
    except (TypeError, ValueError) as exc:
        raise ConfigurationError("Invalid assistant configuration") from exc


def environment_config() -> LLMConfig:
    load_dotenv(override=False)
    values = [os.getenv(k) for k in ("PILOT_INPUT_PRICE_PER_MILLION", "PILOT_CACHED_INPUT_PRICE_PER_MILLION", "PILOT_OUTPUT_PRICE_PER_MILLION")]
    if any(values) and not all(values):
        raise ConfigurationError("All three price rates must be configured together")
    return LLMConfig(model=os.getenv("PILOT_MODEL") or os.getenv("PILOT_LIVE_MODEL"),
                     api_key_env=os.getenv("PILOT_API_KEY_ENV") or "OPENAI_API_KEY",
                     pricing=Pricing(*values) if all(values) else None)
