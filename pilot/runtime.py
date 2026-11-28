"""Explicit application initialization from one optional .env file."""
from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

from pilot.llm.client import ConfigurationError, LLMConfig, Pricing, ResponsesClient
from pilot.memory.manager import MemoryManager
from pilot.memory.store import MemoryStore


@dataclass(frozen=True)
class Runtime:
    data_dir: Path
    store: MemoryStore
    memory: MemoryManager
    llm: ResponsesClient


def initialize_runtime(env_file: str | Path = ".env", *, data_dir: str | Path | None = None) -> Runtime:
    """Load configuration, preserving existing environment; initialize local databases.

    Relative default paths are resolved against the caller's working directory.
    No API request is made during initialization.
    """
    load_dotenv(dotenv_path=env_file, override=False)
    model = os.getenv("PILOT_MODEL") or os.getenv("PILOT_LIVE_MODEL")
    if not model:
        raise ConfigurationError("Set PILOT_MODEL or PILOT_LIVE_MODEL")
    api_key_env = os.getenv("PILOT_API_KEY_ENV") or "OPENAI_API_KEY"
    values = [os.getenv(name) for name in ("PILOT_INPUT_PRICE_PER_MILLION", "PILOT_CACHED_INPUT_PRICE_PER_MILLION", "PILOT_OUTPUT_PRICE_PER_MILLION")]
    if any(v is not None and v != "" for v in values) and not all(v is not None and v != "" for v in values):
        raise ConfigurationError("All three price rates must be configured together")
    pricing = Pricing(*values) if all(values) else None
    config = LLMConfig(model=model, api_key_env=api_key_env, pricing=pricing)
    directory = Path(data_dir if data_dir is not None else os.getenv("PILOT_DATA_DIR") or "data")
    client = ResponsesClient(str(directory), config)
    store = MemoryStore(str(directory))
    return Runtime(directory, store, MemoryManager(store), client)


if __name__ == "__main__":
    runtime = initialize_runtime()
    print(f"Pilot initialized: model={runtime.llm.config.model}; data_dir={runtime.data_dir}")
