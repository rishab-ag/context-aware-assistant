# Context-aware assistant

Pilot helps account managers carry client knowledge across short conversations. It preserves conversation evidence, tracks account-scoped facts and corrections, and answers within an 8,000-input-token limit. A history-only baseline is included for comparison.

## Solution

User messages are saved before any model request. When the complete user history fits, Pilot sends it directly; otherwise, it selects recent conversation alongside structured memories and independent raw-message evidence. Memory extraction is best effort: an output-limited extraction is deferred, while the original message remains available for retrieval.

```mermaid
flowchart LR
    User --> Assistant
    Assistant --> Store[(User-scoped SQLite)]
    Assistant --> Extract[Structured extraction]
    Extract --> Store
    Store --> Context{History fits?}
    Context -->|Yes| History[Full history]
    Context -->|No| Retrieval[Structured and raw evidence + recent history]
    History --> Model[OpenAI Responses API]
    Retrieval --> Model
    Model --> Assistant
```

SQLite keeps state local to the supplied `data_dir`. Source-linked evidence and recorded/effective times support corrections. Complete reply requests are counted before generation and checked against provider-reported usage afterward. The [decision log](DECISIONS.md) explains the trade-offs; [architecture](docs/architecture.md) covers details.

## Prerequisites

- Docker and Docker Compose for the recommended setup; alternatively Python 3.11+.
- An OpenAI API key and a model available to your account for interactive use. Model requests are paid.

## Quick Start: Docker

```sh
cp .env.example .env
# Edit .env: set OPENAI_API_KEY and PILOT_MODEL, e.g. gpt-5.4-mini.
docker compose run --build --rm app python -m pilot.runtime --chat
```

Enter messages at the prompt; type `/quit` to exit. **Each message makes paid API calls**, including extraction and generation. Data is initialized automatically in the `pilot-data` Docker volume and survives container restarts. Reopen the command to start a new session for the same manual user.

## Alternative: native Python

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Edit OPENAI_API_KEY and PILOT_MODEL in .env.
python -m pilot.runtime --chat
```

Native data defaults to `data/`; the constructor stores all state under the `data_dir` supplied by the caller. Run `python -m pilot.runtime` without `--chat` to initialize databases without a model call.

## Configuration

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | API credential; never commit `.env`. |
| `PILOT_MODEL` | Response and extraction model. |
| `PILOT_API_KEY_ENV` | Optional name of the credential variable; defaults to `OPENAI_API_KEY`. |
| `PILOT_DATA_DIR` | Optional data directory; native default `data/`, Docker default `/data`. |
| `PILOT_INPUT_PRICE_PER_MILLION`, `PILOT_CACHED_INPUT_PRICE_PER_MILLION`, `PILOT_OUTPUT_PRICE_PER_MILLION` | Optional estimated-cost rates; set all three together. |

The public interface is `pilot.assistant.Assistant(data_dir, config)`, with `start_session`, `chat` and `end_session`; `chat` returns `Reply(text, input_tokens)`. Supply the business timestamp for each operation. Naive timestamps are interpreted as UTC. See [architecture](docs/architecture.md) for configuration defaults and API details.

## Example interactions

The following are **illustrative prompts and expected behavior**, not recorded outputs. Responses depend on the model and evidence.

- **Recall:** “Birch's contact Ana prefers one-page proposals.” Later: “What format does Ana prefer?”
- **Correction:** “Correction: Ana now prefers two pages.” Later: “What is her current preference?”
- **Restart:** Record a preference, `/quit`, reopen the chat, then ask for it. The local state is reused.
- **Account isolation:** Record Birch's and Cedar's contacts separately, then ask for Birch's contact. The answer should avoid attributing Cedar's contact to Birch.
- **Unknown information:** Ask for a date that was never recorded. The assistant should acknowledge it is unknown.

These examples are not a guarantee of correct model behavior. The command-line chat uses one manual user; use the Python interface to test isolation between users.

## Tests and evaluation

Tests use mocks and make **no paid API calls**:

```sh
# Docker: default command runs the deterministic test suite.
docker compose run --build --rm app
# Native: pytest is a development dependency.
python -m pip install pytest
python -m pytest -q -m 'not live' -p no:cacheprovider
```

The evaluator can run either assistant or both on scenarios. This mock run is free, writes to a new directory and does not measure model quality:

```sh
python -m evaluation validate scenarios/custom/01_long_term_preference.jsonl
python -m evaluation run --mode mock --system both --output out/mock-example scenarios/custom/01_long_term_preference.jsonl
python -m evaluation report out/mock-example/results.json
```

Use `--system baseline` or `--system proposed` to run one system. For Docker, use an output under `/data`, for example `docker compose run --rm app python -m evaluation run --mode mock --system both --output /data/mock-example scenarios/custom/01_long_term_preference.jsonl`. The named volume persists `/data`; choose a new output path. Live evaluation requires `--mode live`, explicit `--approve-paid`, pricing and a spending limit, and **incurs API charges**. The [historical plan](docs/final-evaluation-plan.md) records the guarded commands and settings used; do not rerun completed evaluations unnecessarily.

Regenerate the existing comparison from preserved evidence, **without API calls**:

```sh
python -m tools.generate_final_comparison
```

## Results and limitations

On 13 synthetic probes, the proposed assistant passed **11/13** and the baseline **10/13**. Their sole difference was a separately run genuine context-pressure probe; they tied on the other 12. Median latency was 4.16 seconds proposed versus 2.01 seconds baseline, and estimated assistant cost was $0.16198050 versus $0.06140340, excluding $0.03951600 in combined judging costs. The proposed system used less generation context but more total tokens. See the [comparative report](docs/final-comparison.md) for per-scenario answers, denominators, compatible-run provenance and scoring limitations.

The dataset is small and synthetic. Literal checks and model judgments can disagree; holdout evidence matching has a documented annotation mismatch. In this evaluation 12/48 extraction calls were deferred; a correction and its predecessor can remain active under different attribute names. Account ambiguity and long-history retrieval remain difficult, and no production security, retention or deletion policy is claimed. The three official sample files and midday product update were not supplied and were not fabricated or evaluated.

**Total known estimated project API expenditure: $0.34495590**, plus unknown earlier charges; this is not reconciled billing. [Preserved evidence and ledger](evaluation_artifacts/README.md) substantiate the reported comparison.

## Repository

```text
pilot/                 Assistant, context, memory, LLM and telemetry
baseline/              History-only comparison assistant
evaluation/            Scenario replay, metrics and spending guard
scenarios/             Custom and synthetic pressure scenarios
evaluation_artifacts/  Final results, manifests and ledger
docs/                  Assignment, architecture and evaluation report
tests/                 Deterministic tests and fixtures
tools/                 Report and token-count utilities
```
