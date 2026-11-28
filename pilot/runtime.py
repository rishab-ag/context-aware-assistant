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
    import argparse
    from dataclasses import asdict
    from datetime import datetime, timezone
    from uuid import uuid4

    parser = argparse.ArgumentParser(description="Initialize Pilot or start an optional manual session")
    parser.add_argument("--chat", action="store_true", help="Start an interactive session (makes paid model requests)")
    args = parser.parse_args()
    runtime = initialize_runtime()
    if not args.chat:
        print(f"Pilot initialized: model={runtime.llm.config.model}; data_dir={runtime.data_dir}")
    else:
        from pilot.assistant import Assistant
        assistant = Assistant(str(runtime.data_dir), asdict(runtime.llm.config))
        user, session = "manual", uuid4().hex
        assistant.start_session(user, session, datetime.now(timezone.utc))
        print("Enter a message, or /quit to finish.")
        while True:
            try:
                message = input("> ")
            except EOFError:
                break
            if message.strip() == "/quit":
                break
            if not message.strip():
                continue
            try:
                reply = assistant.chat(user, session, message, datetime.now(timezone.utc))
                print(f"{reply.text}\n[input tokens: {reply.input_tokens}]")
            except Exception as exc:
                print(f"Request failed ({type(exc).__name__}); the user message may have been saved.")
        assistant.end_session(user, session, datetime.now(timezone.utc))
