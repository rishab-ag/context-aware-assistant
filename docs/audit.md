# Independent submission audit

Audit date: 2026-11-29. No paid calls were made. This is a source and mocked-test review, not evidence of model accuracy or a live comparative evaluation. The requested original sample files and midday update are absent. The review included files staged or untracked at the start; the existing index was preserved.

## Assignment compliance

| Requirement | Status | Evidence and qualification |
| --- | --- | --- |
| Exact `Assistant` / `Reply` interface | PASS | `pilot/assistant.py:19` and `tests/test_smoke.py`; baseline exposes the same interface. |
| Python 3.11+ | PARTIAL | Python 3.12.16 and Docker Python 3.12 passed. Python 3.11 was unavailable and not run. |
| Native installation from `requirements.txt` | NOT VERIFIED | A clean isolated Python 3.12 environment installed `requirements.txt` and passed imports and `pip check`; sandbox DNS required an approved network-enabled retry. |
| 8,000-token reply limit | PARTIAL | `pilot/llm/client.py:175` counts complete input and rejects preflight overruns; actual reported overruns fail after generation. Provider-count accuracy and model compatibility have not been verified for this complete workflow. |
| Persistence and abandoned sessions | PASS | `pilot/assistant.py:63`, `pilot/memory/store.py`, and integration tests commit before provider requests and reopen state. |
| Cross-user isolation | PARTIAL | Scoped SQL, composite foreign keys and `pilot/memory/ownership.py` checks pass deterministic tests. Concurrent, hostile production operation has not been independently tested. |
| Multi-account sessions and identity | PARTIAL | `pilot/assistant.py:92`, `pilot/memory/entity_resolver.py` and retrieval tests support explicit accounts; ambiguity, same-name contacts and pronouns can reduce recall or require clarification. |
| Supplied business timestamps | PARTIAL | UTC normalization and query-time temporal projection cover out-of-order corrections in deterministic tests; cue and cardinality interpretation remain heuristic. |
| Faithful baseline | PARTIAL | `baseline/assistant.py:42` uses a scoped newest-first window with matching model configuration. Binary search assumes monotonic counts and complete messages; a count failure on a large full history stops rather than finding a smaller window. |
| Reproducible comparative evaluation and costs | FAIL | `evaluation/runner.py` and `evaluation/report.py` generate reports, but required live baseline/system runs, judge outcomes, authoritative total spend, and official samples are missing. Failed retries and counting costs can remain unknown. |
| Midday update and scenario | FAIL | The actual product update was not supplied and cannot be implemented or evaluated honestly. |
| No hardcoded scenario answers | PASS | Response path uses retrieval and model output, not scenario-specific branches. Mock answers and synthetic expected values are test fixtures, not live results. |
| README / decision log | PARTIAL | Setup and limitations are documented; required measured comparative results, complete spend, midday update and external-source discussion are missing. Decision log was shortened for the three-page constraint; actual printed pagination depends on renderer. |

## Findings and disposition

### Critical — fixed: evaluation guard could be bypassed

`evaluation.runner.run(..., mode='live', guard=None)` previously invoked real assistants without the CLI's approval or spending guard; direct `mode='mock'` could also construct real assistants unless the caller patched clients. The runner now rejects unapproved/unguarded live replay and installs mock clients internally in mock mode. Regression tests are in `tests/test_audit_regressions.py`. This protects the evaluation runner, not arbitrary direct use of the OpenAI SDK or another process.

### High — resolved: conflicting future-effective corrections

The prior implementation mutated one `valid_to` and lifecycle on whichever row was active at write time, so out-of-order effective dates produced overlapping current values. `pilot/memory/manager.py` now projects source-backed revisions by effective and knowledge time; retrieval uses that projection. The former strict expected failure now passes. `tests/test_temporal_consistency.py` covers out-of-order and backdated corrections, equal timestamps, cancellation, disputes, temporary and multi-valued facts, restart and retrieval. A migration preserves existing records and defaults legacy cardinality to single. Correction cues and cardinality classification remain heuristic; explicit cancellation requires literal wording and an exact future timestamp.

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

The OpenAI SDK uses a private strict-schema helper and is version-pinned; future SDK updates require review. There is no migration system, production secrets manager, retention policy, or concurrency load test. `.env` and database paths are ignored by Git and Docker; the name scan found only the intentionally tracked `.env.example`, without inspecting or printing secrets. The Docker image runs non-root. A clean isolated Python 3.12 requirements installation and import check passed; model compatibility and real-world scale remain unverified.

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

## Initial audit validation (superseded by temporal fix below)

- Native: `/Users/onb/Documents/context-aware-assistant/.venv/bin/python -m pytest -q -m 'not live' -p no:cacheprovider` — 136 passed, 2 deselected, 1 strict xfailed.
- Docker: `docker compose run --rm -e PILOT_LIVE_TEST=0 -e PILOT_LIVE_EXTRACTION=0 app python -m pytest -q -m 'not live' -p no:cacheprovider` — 136 passed, 2 deselected, 1 strict xfailed.
- Baseline benchmark: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python benchmarks/retrieval.py`. After benchmark used the same script and interpreter against the audited working copy.
- Profiling: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. <repository-venv>/bin/python -m cProfile -o /private/tmp/pilot-audit.prof benchmarks/retrieval.py`.
- Existing environment: `.venv/bin/python --version` reported Python 3.12.16; `.venv/bin/python -m pip check` reported no broken requirements.

**Not ready for submission or paid evaluation.** The demonstrated temporal inconsistency is addressed; reconcile available budget and pricing, obtain the actual samples and midday update, then explicitly authorize and perform the required evaluation. No live evaluation was run in this audit.

## Temporal fix validation (2026-11-29)

- Native and Docker deterministic suites: 150 passed, 2 live tests deselected, no expected failures.
- Clean Python 3.12.16 environment: `python -m venv /private/tmp/pilot-temporal-clean`, `.../bin/python -m pip install -r requirements.txt`, `.../bin/python -m pip check` and module imports succeeded. No API calls were made. Python 3.11 was not found on checked paths.
- Same benchmark script and dataset: 347.849 ms median, 447.908 ms p95, 3,567,616 bytes. The previous audit's post-optimization run was 292.238 ms median, 302.209 ms p95, 3,559,424 bytes. Single-run median rose about 19.0% and p95 about 48.2%; host load and query-time revision reconstruction affect comparison. The output count remained 30, which does not establish recall quality.
- Legacy lifecycle columns are retained as compatibility hints; projection reconstructs state from retained source-backed revisions. Source-less legacy rows cannot be projected as evidence. An actual model's ability to extract correction, cancellation and cardinality fields has not been live-tested.

## Evaluation planning update (2026-11-29)

OpenAI documents free Responses input-token counting and current model prices are recorded in [the staged plan](evaluation-plan.md). Token-count latency and frequency remain tracked. No paid call was made. A $1 combined allocation cannot guarantee completion of all scenarios under their conservative maximum bounds. The guard remains per-run; historical spend is unknown, there is no automatic aggregate cap or interrupted-scenario resume, and scenario/judge hashes are not checked against a pre-approved plan. These remain blockers to unattended paid execution. Official JSONL samples and the midday update remain unavailable.

## Scenario 05 event-retention investigation

The 13.1 live run is preserved in the existing Docker volume. The source message and account/event memory survived restart, but the extracted event was marked temporary. Retrieval filtered the structured memory and, via the same classification, its original raw source. The saved trace contained only the later question. Version `13.2-event-retention-v1` makes event/commitment/deadline records retrievable independent of instruction scope, labels their current validity unverified, and loosens raw fallback for non-preference misclassifications. It retains the temporary-preference gate; incorrect preference metadata without event status can still suppress raw evidence. Raw conversation context is not current authority, although prompt adherence is not guaranteed. There is no complete deterministic event rescheduling/cancellation lifecycle.

The saved provider extraction response was not available. The deterministic fixture reconstructs accepted stored fields and source, not the original provider response. Native and Docker mocked suites passed 162 tests each with two live tests deselected. No paid calls were made for this investigation. This is not evidence that a live answer would now succeed. The original live result predates the implementation version and cannot substantiate final-version comparative quality.

## Independent retrieval review (13.3)

Two saved live failures remain unchanged and predate this version. The structured route previously required a registered account and extraction failure could prevent context construction. Version 13.3 adds a separate scoped raw-message route for a conservatively explicit entity name, without creating an account; it retains provenance and historical/unverified labels. Malformed extraction no longer blocks the raw path, while provider and budget failures continue to fail closed. User/time scoping, unknown names, ambiguous passages, aliases, restart and recorded event classification are covered with mocked-provider tests. Name heuristics, lack of deterministic event-state interpretation, raw-context instructions and user-corpus indexing cost remain limitations. The optional synthetic diagnostics contain source text and should not be used for sensitive data. No live call was made for this work.

## Adaptive context review: version 13.4

The preserved five-scenario live report recorded baseline 4/5 and proposed 2/5. In Scenario 01 the extracted stakeholder preference was rejected because the person was not already registered; the surrounding transaction also lost the new identity. The raw path treated distinct explicit account and stakeholder names as an ambiguous multi-name query and returned no useful history. Structured memory therefore added failure points; the small sample does not quantify how often memory helps or hurts. In Scenario 05 the proposed answer contained the correct date with a planning qualification; its judge treated the added source-status language as unsupported. In Scenario 09 the answer gave the correct value but the judge also objected to qualification/paraphrase. Correct values, genuinely unsupported additions, and missing requirements must be assessed separately. These judgments have not been re-scored or overwritten.

Version 13.4 uses complete scoped history whenever the exact complete request fits; otherwise the existing retrieval architecture applies. Source-backed explicit account/contact relationships can introduce a stakeholder with its preference. Prompts distinguish user uncertainty from internal validation status. A separately identified judge rubric 2 directs equal treatment of reasonable qualifications for both systems; its judgments cannot be silently substituted for the old rubric. Full-history mode removes the failed retrieval dependency only while history fits; a retrieval-mode account/person ambiguity can still cause a miss. Model attribution, temporal reasoning and injection resistance are not guaranteed. Extraction is still run and its costs and failures remain; disabling it without a complete catch-up mechanism risks irrecoverable long-history recall.

Two new synthetic context-pressure scenarios were generated after the design change. They are templated and unreviewed, not real customer conversations; the second is held out from development replay. User content alone is about 70,000 characters per scenario, a rough 17,000-plus tokens at four characters per token, not a provider-verified token count. The offline mock provider always reports 100 tokens and does not validate real context pressure or answer quality. The mocked switch regression explicitly simulates counts on both sides of 8,000.

For both pressure scenarios, 224 turns per system and two probes per system, a dry run with gpt-5.4-mini configured at $0.75/million input and $4.50/million output, 40,000 max input tokens per provider request, 512 max output and zero retries produces a conservative bound of $29.0736 across at most 900 model attempts and 4,006 free token-count attempts. This is a capped-request bound, not a billing guarantee; requests above the configured input cap stop the run. It exceeds the project's remaining budget and is not authorized. No paid call was made.

## Compact evaluation preparation (13.5)

Raw identity parsing had counted a role-labeled contact as another possible account and raw passage matching rejected every use of the word `with`, including ordinary preference wording. The revised bounded role grammar treats explicitly role-labeled names as people and still rejects passages containing other account names. Tests exercise unregistered contacts, identical contact names across accounts, truly ambiguous questions and the development pressure scenario with the retrieval branch forced by a mock count. This remains a lexical heuristic, not proven entity resolution.

Two candidate seven-turn synthetic scenarios were grouped from the earlier scenario generator. The user-content lengths are 39,720 and 39,716 characters; at four characters per token the rough estimates are 9,930 and 9,929 tokens. The holdout uses a separate source but the same templates, and the material has not been independently reviewed for realism. Mock counters do not verify real token pressure. The opt-in `tools.count_scenario_history` module only calls the OpenAI token-counting endpoint and includes a user-only lower-bound request for both prompt formats; it has not been run with credentials. The final answer request is bounded by the existing 8,000-token generation preflight, which has been tested with mocks only.

A seven-turn single-scenario dry run at $0.75/million input, $0.075/million cached input and $4.50/million output reserves a maximum $0.127008 for 14 generation attempts, $0.189756 for 14 extraction attempts and $0.034608 for two judge attempts: $0.351372 total with zero retries and zero count-request charge. Inputs include a 1,024-token reservation margin; limits are 9,024 generation, 15,000 extraction and 20,000 judging, with a 40,000 global count cap. Costs are bounds on permitted attempts, not guarantees of provider invoices. An illustrative expectation of $0.095325 assumes 14 generations at 4,000 input/150 output tokens, seven extractions at 3,500/200, and two judges at 11,000/300; actual usage may differ substantially. No API calls were made.

## Incomplete reply investigation (13.6)

The preserved 13.5 Docker results show the second baseline response had status incomplete, 1,744 input tokens and 512 output tokens. The previous implementation did not persist `incomplete_details` or reasoning-token usage, and the response is unavailable, so the reason and whether output exhaustion caused the failure are unknown. No failed response was treated as a success. The original artifacts remain unchanged.

Both response prompts now share message-sensitive concise acknowledgment guidance. Reply output is 1,024 and helper output 512 by default; settings are explicit and separately bounded in the next evaluation. Telemetry records allowed provider incomplete reasons and reasoning-token counts when present; it does not log full provider responses or prompts. Unsupported reasons become `other`. The provider-default reasoning effort applies equally to both systems, and retries remain zero in the next run. OpenAI documents `none` as the GPT-5.4 mini default, which may change for other models.

The nine-turn corrected scenario at configured gpt-5.4-mini prices, with free counting, per-request input ceilings 9,024/15,000/20,000, output ceilings 1,024/512/512, margin 1,024 and zero retries, has a dry-run maximum $0.483348: replies $0.204768, extraction $0.243972, judges $0.034608. The guard enforces each bound. This is not a billing guarantee; a helper request exceeding its ceiling will stop the run. No paid request was made during this work.

## Output-limited extraction handling (13.7)

The archived 13.6 run failed at proposed event 4: extraction reported `max_output_tokens`, 2,428 input tokens, 512 output tokens and zero reasoning tokens. Its initial baseline completed all turns and its probe was judged unsuccessful. The original response, baseline state, telemetry, result and ledger are preserved. The incomplete extraction had no valid structured output to commit.

Version 13.7 catches only the provider's explicit output-limit reason at the extraction boundary. It persists a user/message-scoped deferred reason and retry ceiling, leaves the original message pending and continues existing context selection; other reasons and critical failures are not suppressed. A successful reply following this case is recorded as a degraded event, with failed helper usage included in costs. Since the analysis helper is unavailable, raw lexical recall and identity disambiguation remain limited. No paid validation was performed.

Baseline reuse was checked against the 13.6 Docker image whose full source fingerprint matched its saved manifest. The baseline assistant, shared client, configuration, telemetry, message store, reply contract, prompt, judge, budget guard, scenario loader, Dockerfile and requirements fingerprints are captured in `evaluation/baseline_136_fingerprint.json`; these components remain identical in 13.7. The saved baseline and a future proposed-only run must use matching scenario hash, model, pricing, output limits, reasoning setting, retries and judge rubric. The comparator refuses mismatches, failed proposed runs and mixed mock/live artifacts, and writes a separate report. Baseline and proposed are separate executions, not a simultaneous paired run; the single observed baseline failure is retained.

## Final-version pressure result and submission blockers

The saved 13.7 proposed-only run completed all nine turns; the compatible earlier baseline completed the same scenario separately. The proposed probe passed (1/1) and the baseline probe failed (0/1), with no context-budget violations. Seven of nine proposed extraction calls exhausted their 512-token output limit and were deferred, so completion demonstrates graceful degradation rather than successful extraction. The final proposed preflight counted 10,685 full-history tokens and used retrieval. The earlier one-page and later two-page quotations reached context; the answer selected the corrected two-page preference. The judge found no unsupported factual claims in either response.

A material temporal limitation is visible in the diagnostics: the two preference memories were both labeled active because their extracted attributes differ (`prefers` and `now prefers`). The model reconciled the correction successfully in this case, but deterministic supersession across semantic attribute variants has not been established. Account isolation and raw lexical fallback also remain imperfect. The compact holdout shares a synthetic generator with the development scenario. Do not generalize one probe to a product-quality rate.

The 13.7 proposed run cost $0.06710025 in known provider-reported estimates including its judge and failed extractions; the separately run baseline and its judge cost $0.03646650. The ledger's cumulative known project subtotal is $0.18562275 with earlier charges and final billing unknown. Historical failed runs remain preserved. The remaining 11 custom scenarios and the compact holdout have a guarded maximum $2.359836 under the frozen 13.7 configuration, so a full evaluation cannot be promised under $1. The official sample JSONL files and midday update have not been supplied; no adaptation can be claimed. These estimates describe the earlier planning state; the completed results and current ledger are in `final-comparison.md`.
