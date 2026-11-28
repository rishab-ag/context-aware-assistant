# Independent submission audit

Audit date: 2026-11-29. No paid calls were made. This is a source and mocked-test review, not evidence of model accuracy or a live comparative evaluation. The requested original sample files and midday update are absent. The review included files staged or untracked at the start; the existing index was preserved.

## Assignment compliance

| Requirement | Status | Evidence and qualification |
| --- | --- | --- |
| Exact `Assistant` / `Reply` interface | PASS | `pilot/assistant.py:19` and `tests/test_smoke.py`; baseline exposes the same interface. |
| Python 3.11+ | PARTIAL | Python 3.12.16 and Docker Python 3.12 passed. Python 3.11 was not run. |
| Native installation from `requirements.txt` | NOT VERIFIED | Existing repository environment passed `.venv/bin/python -m pip check`; a clean offline install was not performed. |
| 8,000-token reply limit | PARTIAL | `pilot/llm/client.py:175` counts complete input and rejects preflight overruns; actual reported overruns fail after generation. Provider-count accuracy and model compatibility have not been verified for this complete workflow. |
| Persistence and abandoned sessions | PASS | `pilot/assistant.py:63`, `pilot/memory/store.py`, and integration tests commit before provider requests and reopen state. |
| Cross-user isolation | PARTIAL | Scoped SQL, composite foreign keys and `pilot/memory/ownership.py` checks pass deterministic tests. Concurrent, hostile production operation has not been independently tested. |
| Multi-account sessions and identity | PARTIAL | `pilot/assistant.py:92`, `pilot/memory/entity_resolver.py` and retrieval tests support explicit accounts; ambiguity, same-name contacts and pronouns can reduce recall or require clarification. |
| Supplied business timestamps | PARTIAL | UTC normalization and temporal filters are used, but out-of-order effective corrections can expose multiple apparently active facts (`tests/test_memory_manager.py:243`). |
| Faithful baseline | PARTIAL | `baseline/assistant.py:42` uses a scoped newest-first window with matching model configuration. Binary search assumes monotonic counts and complete messages; a count failure on a large full history stops rather than finding a smaller window. |
| Reproducible comparative evaluation and costs | FAIL | `evaluation/runner.py` and `evaluation/report.py` generate reports, but required live baseline/system runs, judge outcomes, authoritative total spend, and official samples are missing. Failed retries and counting costs can remain unknown. |
| Midday update and scenario | FAIL | The actual product update was not supplied and cannot be implemented or evaluated honestly. |
| No hardcoded scenario answers | PASS | Response path uses retrieval and model output, not scenario-specific branches. Mock answers and synthetic expected values are test fixtures, not live results. |
| README / decision log | PARTIAL | Setup and limitations are documented; required measured comparative results, complete spend, midday update and external-source discussion are missing. Decision log was shortened for the three-page constraint; actual printed pagination depends on renderer. |

## Findings and disposition

### Critical — fixed: evaluation guard could be bypassed

`evaluation.runner.run(..., mode='live', guard=None)` previously invoked real assistants without the CLI's approval or spending guard; direct `mode='mock'` could also construct real assistants unless the caller patched clients. The runner now rejects unapproved/unguarded live replay and installs mock clients internally in mock mode. Regression tests are in `tests/test_audit_regressions.py`. This protects the evaluation runner, not arbitrary direct use of the OpenAI SDK or another process.

### High — unresolved: conflicting future-effective corrections

`pilot/memory/manager.py:169` supersedes the presently active row without reconstructing a full effective-time chain. Recording a correction effective on day 4, then one effective on day 2, can expose two active confirmed values on day 3. `tests/test_memory_manager.py:243` is a **strict expected failure** reproducing this. A safe fix requires preserving recorded-time and effective-time history, including backdated/out-of-order changes and existing databases. A local overwrite would destroy point-in-time evidence or mask conflicts. Block submission and live evaluation pending a tested migration or a conservative, durable fail-closed policy.

### High — unresolved: project-wide spend is unknown

The guard (`evaluation/budget.py:29`) reserves within one run based on operator-provided pricing, counting-charge bounds and a token margin. It cannot reconcile earlier 429 attempts, prior live usage, other processes, concurrent runs or provider billing. A $5 per-run ceiling is not proof of $5 remaining. Unknown costs are not zero; obtain authoritative balance and reliable per-request charge bounds before any paid evaluation. Scope-wide reservation is conservative only under those stated assumptions.

### High — fixed: retry costs understated in evaluation summaries

A successful retry previously contributed the last response's known cost while earlier attempts' possible costs were not identified. `evaluation/metrics.py` and judge reporting now expose `unknown_retry_attempts`; reservations are retained for every attempt. This does not reconstruct actual charges.

### Medium — judge failures were reported as model failures

An exception after generating a valid probe response previously set its quality verdict to false. The runner now marks it `judging_failed` and unassessed; it remains in the overall denominator. Deterministic failure remains a failure. See `tests/test_audit_regressions.py`.

### Medium — incomplete extraction and retrieval

A raw message naming an account absent from the identity store cannot be recovered when resolution is unresolved; `tests/test_audit_regressions.py` demonstrates the abstention. FTS misses semantic paraphrases; source quotations and a model's `confirmed` label do not prove factual entailment. Temporary preference expiry is unknown and raw-history fallback can omit scope information when extraction misses it. Context instructions reduce, but do not prove resistance to, prompt injection. Multi-account comparisons and identical contact names remain model-sensitive. These are limitations requiring measured scenarios and, for durable facts, a more explicit uncertainty/identity design.

### Medium — benchmark and evaluation fairness

The context-pressure scenario is a synthetic support handover and its provider token count has not been measured. Several scenarios favor durable-memory recall; `11_short_baseline.jsonl` provides a short-history baseline opportunity but no live outcome. No judge quality, model answer, fairness improvement or retrieval recall can be inferred from mock verdicts. Same-user judge evidence is selected at or before the probe timestamp; expectations are not passed to assistants (`evaluation/runner.py:112`).

### Low — dependency and operational limitations

The OpenAI SDK uses a private strict-schema helper and is version-pinned; future SDK updates require review. There is no migration system, production secrets manager, retention policy, or concurrency load test. `.env` and database paths are ignored by Git and Docker; the name scan found only the intentionally tracked `.env.example`, without inspecting or printing secrets. The Docker image runs non-root. No clean dependency installation, model compatibility or real-world scale test was performed.

## Retrieval benchmark and profile

Same `benchmarks/retrieval.py` command, local machine and synthetic dataset, 30 sequential queries: 15 accounts, 180 sessions, 2,700 user messages and 2,700 memories. Values vary with host load; there was one unprofiled run before and one after. Database sizes include FTS indexes.

| Measurement | Before | After | Change |
| --- | ---: | ---: | ---: |
| Median | 597.076 ms | 292.238 ms | 51.06% lower |
| P95 | 785.409 ms | 302.209 ms | 61.52% lower |
| Database size | 3,559,424 bytes | 3,559,424 bytes | unchanged |
| Returned items | 30–30 | 30–30 | unchanged count, not a quality metric |

`cProfile` on the original benchmark attributed 9.50 s cumulative to repeated `_mentioned` calls and 6.08 s to the FTS source-match query across 30 queries; SQLite executions consumed 6.50 s total. The temporary scoped FTS corpus is retained to avoid cross-user influence on ranking. Optimization compiled account patterns per request, used an FTS-first join, and avoided the manager's redundant per-memory source reads. Existing retrieval/isolation tests passed, but benchmark counts do not prove ranking or recall equivalence on all corpora.

## API efficiency

The normal proposed turn has one extraction call, one generation call and three token counts. The builder's final counted request and the generation call are separated by mutable Python structures and independent client validation. Reusing the count safely would require an immutable, provider-bound request plus explicit invalidation and matching in the budget guard. The audit leaves the duplicate count in place: latency and unknown counting cost are preferable to weakening the gate without that design. Extraction uses bounded source and history sizes; pending retries are capped at two per message and one prior message per turn; judge results are cached by exact blinded input.

## Validation and readiness

- Native: `/Users/onb/Documents/context-aware-assistant/.venv/bin/python -m pytest -q -m 'not live' -p no:cacheprovider` — 136 passed, 2 deselected, 1 strict xfailed.
- Docker: `docker compose run --rm -e PILOT_LIVE_TEST=0 -e PILOT_LIVE_EXTRACTION=0 app python -m pytest -q -m 'not live' -p no:cacheprovider` — 136 passed, 2 deselected, 1 strict xfailed.
- Baseline benchmark: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python benchmarks/retrieval.py`. After benchmark used the same script and interpreter against the audited working copy.
- Profiling: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. <repository-venv>/bin/python -m cProfile -o /private/tmp/pilot-audit.prof benchmarks/retrieval.py`.
- Existing environment: `.venv/bin/python --version` reported Python 3.12.16; `.venv/bin/python -m pip check` reported no broken requirements.

**Not ready for submission or paid evaluation.** Resolve the demonstrated temporal inconsistency, reconcile available budget and pricing, obtain the actual samples and midday update, then explicitly authorize and perform the required evaluation. No live evaluation was run in this audit.
