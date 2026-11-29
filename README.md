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

## Comparative results and limitations

The [final comparative report](docs/final-comparison.md) records 13 synthetic probes per system: baseline **10/13**, proposed **11/13**. They tied on all 12 probes in the two final batches; the proposed assistant passed a separately run development pressure probe the baseline failed. Two recorded failures per system resulted from literal checks even though the LLM judge accepted the answers. These are preserved scores, not claims of clinical or independently reviewed accuracy. Across 48 replies each, median latency was 2.01 seconds baseline and 4.16 seconds proposed; estimated assistant costs were $0.06140340 and $0.16198050 respectively, excluding combined judge cost of $0.03951600.

The proposed assistant completed despite 12/48 extraction calls exhausting their output limit. Structured extraction may miss information, and corrections with different attribute names can remain simultaneously active. The holdout shared a generator with the development scenario and did not exceed the context limit. The retrieval-recall metric has an exact-match annotation mismatch explained in the report. Synthetic diagnostics should not be enabled for real customer data.

The known project estimated API expenditure is **$0.34495590**, plus unknown earlier charges; this is not reconciled provider billing. Original results and manifests are in [evaluation_artifacts](evaluation_artifacts/README.md). Full synthetic runs, including SQLite telemetry, are exported locally under ignored `out/evaluation-artifacts/` and remain in the Docker volume.

The official three sample JSONL files and midday product update were not supplied. They have not been invented, evaluated or implemented. The optional older context-pressure scenario and prior implementation experiments are excluded from the final aggregate. See [audit](docs/audit.md) and [decisions](DECISIONS.md).

## Evaluation

```sh
# Validate or run deterministic mock evaluation; output must be new.
python -m evaluation validate scenarios/custom/01_long_term_preference.jsonl
python -m evaluation run --mode mock --system both --output out/mock-example scenarios/custom/01_long_term_preference.jsonl
# Regenerate an existing run's report without API calls.
python -m evaluation report out/mock-example/results.json
```

Paid runs require separate explicit approval. Estimates, guarded commands, provenance and the cumulative budget limitation are in the [remaining evaluation plan](docs/final-evaluation-plan.md). Do not enable synthetic diagnostics on real customer data.

Regenerate the consolidated measured report without API calls: `python -m tools.generate_final_comparison`. Running a new live evaluation requires explicit approval and incurs cost.
