# Decision log

## Diagnosis

Session-only context loses facts and preferences. Sending all history can bury important evidence, raise cost and mix accounts. These are user reports and design hypotheses, not measured improvements. Raw user turns are retained under the constructor's directory, committed before provider requests, and associated with a user and session. Timestamps come from the harness; naive times are treated as UTC.

## Design and trade-offs

- SQLite provides local persistence, foreign-key ownership, transactions and stable message ordering. It uses the default rollback journal and a five-second timeout. Retention, deletion, encryption, concurrency testing and schema migrations remain open. Ended sessions reject new chats; abandoned sessions retain committed messages.
- A bounded structured helper proposes memories and query analysis. The manager validates ownership and literal source quotations, retains versions and makes repeated processing idempotent. Source matching does not prove meaning. Pending extraction retries are capped; errors propagate. Source-backed revisions are projected using separate effective and knowledge times; explicit single-valued corrections are ordered deterministically, while unresolved disputes and multi-valued facts remain independent. The earlier out-of-order correction defect is covered by a passing regression test.
- Exact user-scoped account and stakeholder resolution, scoped FTS5/BM25 and recent conversation provide evidence, not answers. Multi-account and pronoun handling, paraphrases and temporary expiry can fail. The independent raw path can recover explicitly named unregistered accounts, but conservative identity matching can miss relevant evidence. The retrieval audit eliminated repeated regex compilation, an inefficient FTS join order and redundant source reads; ranking remains scoped to the requesting user and selected accounts.
- Context construction prioritizes relevant durable preferences and facts, preserves provenance and labels uncertainty. All supplied text is untrusted. The provider counts the complete request before generation, the shared client recounts immediately before sending, and actual input usage is checked afterward. The duplicate count costs latency but protects against request mutation; provider count discrepancies can only be detected after generation. There is no hidden conversation state.
- The independent baseline uses its own database, the same model configuration and substantively equivalent grounding instructions, and selects the newest complete cross-session history that fits. Its binary search assumes token counts are monotonic as messages are added. Both systems retain their own outputs.
- Evaluation replays independent scenarios with blinded structured judging and deterministic checks. Mock results establish plumbing only. Failed probes remain in denominators; judge outages are unassessed. Live runs require approval, a per-attempt reservation, explicit price bounds and a run budget; the proposed staged allocation is at most $1 in total. Previous failed-request costs are unknown; OpenAI documents Responses token counting as free; reconcile actual remaining balance before live execution. Estimates cannot guarantee final provider billing.

## Alternatives and assumptions

Recency alone is simpler and is retained as the required baseline. Full history eventually exceeds the budget; a vector store adds operational complexity before lexical retrieval is evaluated. Exact identity matching favors isolation over recall. The design assumes account identity can be resolved from explicit names or safe context and that business timestamps are reliable. If not, add explicit disambiguation or stronger provenance rather than guessing. At 15 accounts over six months, relevance, repeated FTS scans and prompt size may become bottlenecks; the benchmark in `docs/audit.md` measures latency, not product quality. External source comparisons have not yet been documented.

## Evidence and outstanding work

Two previously approved live checks and their partial spend are recorded in `docs/live-validation.md`; cumulative spend is unknown. No paid audit calls were made. The supplied official scenarios and midday update are absent, and the earlier comparative live results do not establish performance for the new implementation. Do not claim submission readiness until budget reconciliation, the real update and required measured evaluation are resolved. See `docs/audit.md` for the compliance matrix, audit findings and measured tests.

## Temporal projection decision

Reconstruct revision state from retained original rows and quotations at read time, rather than maintaining mutable intervals across every effective-time permutation. This keeps existing evidence and handles out-of-order, backdated and same-time corrections, at the cost of query work. Existing interval fields remain compatibility hints. A non-destructive migration adds cardinality and explicit, source-backed cancellation events. Single-valued is the legacy default; multi-valued attributes require explicit classification, and cancellation requires literal wording and an exact future timestamp. Correction cues and extraction are heuristic: their interpretation is not independently verified. See `docs/audit.md` for validation, measured latency and remaining blockers.

The offline [evaluation plan](docs/evaluation-plan.md) uses current OpenAI pricing and a zero counting-request charge, and separates heuristic typical cost from guarded worst-case assumptions. The sum of maximum bounds exceeds $1, so completion is not guaranteed. Run-level budgets do not enforce a cumulative cap across processes; interrupted scenarios cannot resume automatically.

## Event retention after live failure

Scenario 05 exposed a mismatch between event retention and temporary instruction scope. Version 13.2 retains dated event, commitment and deadline evidence independently of that scope, without inferring occurrence or current validity. Raw evidence is historical and unverified; temporary preference gating still trades fallback recall for avoiding reuse of expired overrides. Cancellation and rescheduling state are not fully resolved. The saved live failure remains historical, and mocked regression tests do not establish live quality. New run manifests identify the implementation and source fingerprint; see `docs/audit.md`.

## Independent evidence paths

Two live failures showed that account registration and model classifications could block historical recall. Version 13.3 adds a user-scoped lexical raw-message path alongside structured retrieval. Explicit single-name matching and source verification prioritize isolation over recall; raw passages remain historical and unverified, and do not automatically establish current truth. Invalid extraction can leave a message pending while retrieval continues; serious provider and budget errors propagate. Synthetic-only opt-in diagnostics expose evidence selection without putting prompts in normal telemetry. The two earlier live failures remain historical; mocked evidence-flow tests do not prove live quality. See `docs/architecture.md` for remaining limits.

## Adaptive context (13.4)

The five-scenario live comparison favored the baseline (4/5 vs 2/5); model extraction, entity resolution and retrieval added failure points and cost. When complete scoped history fits, send it directly without duplicated structured memories; otherwise retain independent raw and structured retrieval. Provider counting protects the reply limit, while ingestion remains unchanged to avoid silent long-term information loss. The extra full-history count and unchanged helpers have latency and cost; full-history attribution still depends on model behavior. New stakeholders require explicit same-quote account and contact-role evidence. Judge rubric 2 separately clarifies reasonable qualifications; historical judgments remain intact and are not directly comparable. Synthetic holdouts and offline mocks do not prove live improvement. See the audit for cost and limitations.

## Compact evaluation and contact identity (13.5)

Role-labeled account contacts are distinguished from additional account names in the independent raw path, with original-user source checks and conservative ambiguity handling retained. This deliberately limited grammar trades recall for isolation. Separate enforced per-purpose request ceilings produce a lower, still conservative evaluation bound; a ceiling violation stops rather than truncates the run. Compact synthetic scenarios reduce the number of model operations, but are templated and share a generator. Provider token pressure, actual answer quality and whether smaller purpose caps permit every call remain unverified. No paid calls were made.

## Reply output and diagnostics (13.6)

Use identical message-sensitive concise acknowledgment instructions for both systems. Separately cap reply output at 1,024 and helper output at 512; neither changes the 8,000 reply-input limit. Record allowlisted incomplete reason and reasoning-token usage without storing raw responses. The prior failure reported 512 output tokens but did not retain its provider reason, so a token-cap cause is plausible, not proven. Both systems retain the same provider-default reasoning setting. The next evaluation uses zero retries and the per-purpose cost bound; see the frozen run plan.

## Extraction degradation (13.7)

An output-limited structured extraction leaves the original message pending with a durable reason and no automatic repeat; incomplete data is never saved as memory. The reply continues using existing context and raw evidence so probabilistic extraction is not a single point of failure. Other provider or infrastructure failures remain fatal. Deferring structured extraction sacrifices structured coverage until an explicit future reprocessing workflow; lexical fallback is not a recall guarantee. A separate compatibility-checked comparison can reuse the saved 13.6 baseline and judge result without replaying it.
