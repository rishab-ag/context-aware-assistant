# Pilot memory foundation

Pilot is an account manager assistant intended to recall account-specific history across sessions while grounding answers in evidence. SQLite persistence and session lifecycle are implemented. `chat()` raises `NotImplementedError`; model integration, memory extraction, retrieval, and evaluation are not implemented.

## Setup

Python 3.11 or later is required. Install runtime requirements with `pip install -r requirements.txt`. The current implementation has no runtime dependencies. To run tests, install pytest separately (`python -m pip install pytest`), then run `python -m pytest`.

The future harness supplies `config` with `model` (provider model name) and `api_key_env` (the name of the environment variable containing the API key). Neither is read during import. No provider or additional configuration is selected yet; never commit credentials.

The supplied sample scenario files and the midday update were not provided with the assignment text used here. Running scenarios, evaluation, and reporting API spend are later-phase deliverables; no API calls are implemented in this foundation. See [architecture](docs/architecture.md) and [decisions](DECISIONS.md).

For a standard-library persistence test run, use `python -m unittest discover -s tests -p test_store.py -v`. Runtime state is stored in `pilot.sqlite3` under the `data_dir` passed to `Assistant`. Naive input timestamps are treated as UTC; aware timestamps are normalized to UTC.
