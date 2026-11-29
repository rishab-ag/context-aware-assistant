# Context-aware assistant

Pilot is an account assistant with user-scoped SQLite history, evidence-linked memory and an 8,000-input-token reply limit. It uses full history when it fits and account-scoped structured and raw retrieval otherwise. A recency baseline implements the same public interface.

## Setup

Python 3.11+ and an OpenAI API key are required for model calls. From the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest
cp .env.example .env
# Set OPENAI_API_KEY and PILOT_MODEL in .env; do not commit it.
python -m pilot.runtime
python -m pytest -q -m 'not live' -p no:cacheprovider
```

`python -m pilot.runtime` initializes local databases without an LLM call. By default runtime data is under `data/`; the assignment's `Assistant(data_dir, config)` stores its state under the caller's directory. The optional `python -m pilot.runtime --chat` makes paid model calls. Docker users can run deterministic tests with `docker compose run --build --rm app` and initialize with `docker compose run --rm app python -m pilot.runtime`.

The required interface is `pilot.assistant.Assistant`: construct with `data_dir` and `{"model": "...", "api_key_env": "OPENAI_API_KEY"}`, then call `start_session`, `chat` and `end_session` with harness-supplied datetimes. `Reply.input_tokens` reports actual reply input usage. Unended sessions retain committed messages. Naive datetimes are interpreted as UTC. Optional config includes `max_output_tokens` (1,024), `helper_max_output_tokens` (512), timeout, retries and pricing; see [architecture](docs/architecture.md).

## Evidence and limitations

The compatible separate-run [context-pressure comparison](docs/results-13.7.md) has one synthetic probe: baseline 0/1, proposed 1/1. Proposed completed despite seven of nine extraction calls exhausting their output limit. This is not a general quality result. Several structured facts remain unprocessed, and the old and corrected preferences were both labeled active under different attributes in this run. The synthetic holdout shares a generator with the development scenario.

The 13.3 five-scenario historical comparison favored the baseline 4/5 versus 2/5; it predates the final implementation and cannot be combined with 13.7 scores. Original reports and manifests are in [evaluation_artifacts](evaluation_artifacts/README.md). Full synthetic run directories, including SQLite telemetry and state, are exported locally under ignored `out/evaluation-artifacts/`; the Docker volume is also preserved. The known project estimated API spend is **$0.18562275**, plus unknown earlier charges; this is not reconciled billing.

The official three sample JSONL files and the midday product update were not supplied and have not been invented. The required full final-version comparison has not been completed; the project is not yet a complete assignment submission. See [remaining evaluation plan](docs/final-evaluation-plan.md), [audit](docs/audit.md) and [decisions](DECISIONS.md).

## Evaluation

```sh
# Validate or run deterministic mock evaluation; output must be new.
python -m evaluation validate scenarios/custom/01_long_term_preference.jsonl
python -m evaluation run --mode mock --system both --output out/mock-example scenarios/custom/01_long_term_preference.jsonl
# Regenerate an existing run's report without API calls.
python -m evaluation report out/mock-example/results.json
```

Paid runs require separate explicit approval. Estimates, guarded commands, provenance and the cumulative budget limitation are in the [remaining evaluation plan](docs/final-evaluation-plan.md). Do not enable synthetic diagnostics on real customer data.
