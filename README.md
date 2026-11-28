# Pilot memory foundation

Pilot is an account manager assistant intended to recall account-specific history across sessions while grounding answers in evidence. SQLite persistence, memory extraction, account-aware retrieval, context construction and the `Assistant.chat()` workflow are implemented. Evaluation and the required baseline remain future work.

## Setup

Python 3.11 or later is required. Install runtime requirements with `pip install -r requirements.txt`. Copy `.env.example` to `.env` and provide `OPENAI_API_KEY` and `PILOT_MODEL` (the existing `PILOT_LIVE_MODEL` name is also accepted). Run `python -m pilot.runtime` to load the file and initialize the SQLite databases without a model call; this explicit initializer uses `data/` by default or `PILOT_DATA_DIR` when provided. Existing process environment values take precedence. The required `Assistant(data_dir, config)` interface still accepts the caller’s explicit directory. To run tests, install pytest separately (`python -m pip install pytest`), then run `python -m pytest`.

The harness supplies `config` with `model` (provider model name) and `api_key_env` (the name of the environment variable containing the API key). With `config=None`, the assistant loads those settings from the single `.env` file on the first chat. The assistant uses OpenAI and chat requests incur provider charges. Never commit credentials. For optional manual use, `python -m pilot.runtime --chat` starts a session after configuration; each entered message makes model requests.

The supplied sample scenario files and the midday update were not provided with the assignment text used here. Running scenarios, evaluation, and reporting API spend are later-phase deliverables; the two explicitly approved `gpt-5.4-mini` live checks subsequently passed; see [live validation](docs/live-validation.md). See [architecture](docs/architecture.md) and [decisions](DECISIONS.md).

For a standard-library persistence test run, use `python -m unittest discover -s tests -p test_store.py -v`. Runtime state is stored in `pilot.sqlite3` under the `data_dir` passed to `Assistant`. Naive input timestamps are treated as UTC; aware timestamps are normalized to UTC.

## OpenAI client configuration

Install dependencies with `python -m pip install -r requirements.txt`. Construct `pilot.llm.client.LLMConfig(model=..., api_key_env=...)`; the latter names an environment variable containing the API key. Optional fields are `max_output_tokens` (1024), `timeout_seconds` (30), `max_retries` (2, at most 5), `backoff_seconds` (0.5), and `pricing` (absent by default). `Pricing(input, cached_input, output)` takes configured rates per million tokens in the same currency. No prices are supplied by the application. `ResponsesClient(data_dir, config)` exposes `generate_text()` for user-facing replies and `generate_structured(..., schema=..., purpose=...)` for helper calls. `schema` is a Pydantic model; allowed helper purposes are `extraction`, `query_analysis` and `evaluation`. Dependency injection permits offline tests.

Reply calls use the provider's input-token count endpoint and refuse counts over 8,000; actual provider usage is checked after generation too. The client never truncates content or uses provider conversation history. SDK retries are disabled; the wrapper retries transient rate limits, connection errors and server errors only. Telemetry is written to `telemetry.sqlite3` under `data_dir`, with no prompts or credentials. The count endpoint returns a preflight count, not billable usage: its cost is recorded as unknown, not zero. Provider usage, cached tokens and configured pricing yield estimated generation cost only when all required values are available; unknown values remain unknown. The SDK's strict-schema helper is private, so its version is pinned and changes require review.

The optional paid live test requires explicit opt-in: `PILOT_LIVE_TEST=1 .venv/bin/python -m pytest --run-live tests/test_llm.py -k live`. It loads `.env` after opt-in. Choose a model that supports Responses input counting and structured outputs. An earlier model attempt returned HTTP 429; the later approved `gpt-5.4-mini` text test passed. Avoid placing keys in shell history; set `OPENAI_API_KEY` securely in your environment instead.

## Extraction candidates

`MemoryExtractor(store, client).extract(user_id, message_id, accounts)` reads an existing user message and bounded same-session context, then returns validated but unverified candidates. Use the memory manager to supply persisted user-scoped identity snapshots; direct extractor calls accept caller-supplied snapshots. Quotes are checked against the original message, but that does not prove their meaning supports a candidate. The separate memory manager can persist evidence-linked candidates; these remain unverified model proposals. See [architecture](docs/architecture.md) for ambiguity, time and trust limitations.

The optional paid extraction test runs only when `PILOT_LIVE_EXTRACTION=1`, `PILOT_LIVE_MODEL` and `OPENAI_API_KEY` are set; an earlier attempt returned HTTP 429; the later approved `gpt-5.4-mini` extraction test passed.

## Memory management

`MemoryManager(store).extract_and_process(user_id, message_id, extractor)` loads persisted user-owned identity snapshots, runs extraction and atomically applies its candidates. `process` accepts an already-produced `ExtractionResult`; `as_of` reads account-scoped memories at a supplied timestamp. Exact-match validation and correction cues are conservative heuristics, not semantic verification. The manager never invokes `Assistant.chat()` or retrieval ranking.

## Docker

Docker and Docker Compose are the only host dependencies for container execution. The single Python 3.12 container has no server or published port. The `pilot-data` named volume is mounted at `/data`; pass `/data` or a subdirectory as `data_dir` when constructing `Assistant`, `MemoryStore` or `ResponsesClient`. The runtime defaults to `/data` in Compose, configurable with `PILOT_DATA_DIR`. New named volumes inherit the image's non-root ownership; an existing volume or bind mount must be writable by UID/GID 10001.

```sh
# Build the pinned image and dependencies.
docker compose build

# Run deterministic tests without credentials (the default command).
docker compose run --rm -e OPENAI_API_KEY= -e PILOT_LIVE_MODEL= app

# Start the optional paid interactive chat after explicit approval.
docker compose run --rm app python -m pilot.runtime --chat

# Run an arbitrary module.
docker compose run --rm app python -m unittest discover -s tests -p test_store.py

# Inspect persistent storage.
docker compose run --rm app ls -la /data

# Remove stopped containers and the project network; the named volume remains.
docker compose down
```

For the optional paid live tests, set `OPENAI_API_KEY` and `PILOT_MODEL` in `.env`, then run `docker compose run --rm -e PILOT_LIVE_TEST=1 app python -m pytest --run-live tests/test_llm.py -k live -q` or use `-e PILOT_LIVE_EXTRACTION=1` with `python -m pytest --run-live tests/test_extraction.py -k live -q`. Compose passes variables from the optional `.env` file; use `-e NAME` for shell-provided values not already in that file. Live tests were not run during Docker validation. Environment variables are visible to processes and container inspection; use a suitable secret-management mechanism for production.

**Destructive:** `docker compose down -v` removes the named volume and its databases. Back up any needed data before using it. Docker test runs use pytest temporary directories, not `/data`. The base-image digest and Python dependencies are pinned, but package hashes and an SBOM are not included; updating pins requires a rebuild and review.

Optional price variables `PILOT_INPUT_PRICE_PER_MILLION`, `PILOT_CACHED_INPUT_PRICE_PER_MILLION`, and `PILOT_OUTPUT_PRICE_PER_MILLION` must be set together. When omitted, estimated costs are unknown.

Paid calls require explicit approval. Use mocked tests by default and follow the cost controls in [AGENTS.md](AGENTS.md).

## Account-aware retrieval

`MemoryRetriever(store).retrieve(request)` accepts a validated `RetrievalRequest` with caller-resolved, user-owned account IDs and a supplied `as_of` timestamp. It returns scoped evidence and an explicit status; it makes no model calls. See [architecture](docs/architecture.md) for query fields, provenance, ranking and limitations. `PYTHONPATH=. python benchmarks/retrieval.py` runs the local synthetic benchmark without API access.

## Assistant workflow and failure behavior

`Assistant(data_dir, config)` initializes local state, and `start_session`, `chat`, and `end_session` implement the assignment interface. Configure optional client settings through `config`: `max_output_tokens`, `timeout_seconds`, `max_retries`, `backoff_seconds`, and `pricing` (a mapping containing `input`, `cached_input`, `output`). `chat()` commits the user message before making provider requests; it rejects messages before the session start or after the session ends. An abandoned open session does not lose committed messages. Each turn normally makes one structured extraction/query-analysis call and one reply call, plus three provider token-count requests (one for extraction, one for context selection, one immediately before reply); bounded context reductions or retries can add requests.

Errors propagate instead of fabricating answers. A failed extraction leaves the original message pending; a later chat automatically retries at most one older pending message per turn and at most twice for each message. Exhausted pending messages remain stored for inspection. Generation errors leave committed memories intact and do not store assistant output. All chat timing and model telemetry is stored under `data_dir` without prompt content; provider-reported reply input tokens are returned to the caller. Tests use mocked provider responses and do not establish answer quality. No Phase 8 live calls were made.
