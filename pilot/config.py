"""Configuration shape; no credentials are read at import time."""
from typing import TypedDict


class Config(TypedDict):
    model: str
    api_key_env: str
