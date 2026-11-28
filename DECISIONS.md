# Decision log

## Diagnosis

Session-only context loses facts and preferences. Sending all history can bury important evidence, raise cost and mix accounts. These are user reports and design hypotheses, not measured improvements. Raw user turns are retained under the constructor's directory, committed before provider requests, and associated with a user and session. Timestamps come from the harness; naive times are treated as UTC.

## Design and trade-offs

- SQLite provides local persistence, foreign-key ownership, transactions and stable message ordering. It uses the default rollback journal and a five-second timeout. Retention, deletion, encryption, concurrency testing and schema migrations remain open. Ended sessions reject new chats; abandoned sessions retain committed messages.
- A bounded structured helper proposes memories and query analysis. The manager validates ownership and literal source quotations, retains versions and makes repeated processing idempotent. Source matching does not prove meaning. Pending extraction retries are capped; errors propagate. Source-backed revisions are projected using separate effective and knowledge times; explicit single-valued corrections are ordered deterministically, while unresolved disputes and multi-valued facts remain independent. The earlier out-of-order correction defect is covered by a passing regression test.
- Exact user-scoped account and stakeholder resolution, scoped FTS5/BM25 and recent conversation provide evidence, not answers. Multi-account and pronoun handling, paraphrases and temporary expiry can fail. Unregistered accounts cannot be recovered by raw-history retrieval alone. The retrieval audit eliminated repeated regex compilation, an inefficient FTS join order and redundant source reads; ranking remains scoped to the requesting user and selected accounts.
- Context construction prioritizes relevant durable preferences and facts, preserves provenance and labels uncertainty. All supplied text is untrusted. The provider counts the complete request before generation, the shared client recounts immediately before sending, and actual input usage is checked afterward. The duplicate count costs latency but protects against request mutation; provider count discrepancies can only be detected after generation. There is no hidden conversation state.
- The independent baseline uses its own database, the same model configuration and substantively equivalent grounding instructions, and selects the newest complete cross-session history that fits. Its binary search assumes token counts are monotonic as messages are added. Both systems retain their own outputs.
- Evaluation replays independent scenarios with blinded structured judging and deterministic checks. Mock results establish plumbing only. Failed probes remain in denominators; judge outages are unassessed. Live runs require approval, a per-attempt reservation, explicit price bounds and a budget at most $5. Previous failed requests and counting costs are unknown; reconcile actual remaining balance before live execution. Estimates cannot guarantee final provider billing.

## Alternatives and assumptions

Recency alone is simpler and is retained as the required baseline. Full history eventually exceeds the budget; a vector store adds operational complexity before lexical retrieval is evaluated. Exact identity matching favors isolation over recall. The design assumes account identity can be resolved from explicit names or safe context and that business timestamps are reliable. If not, add explicit disambiguation or stronger provenance rather than guessing. At 15 accounts over six months, relevance, repeated FTS scans and prompt size may become bottlenecks; the benchmark in `docs/audit.md` measures latency, not product quality. External source comparisons have not yet been documented.

## Evidence and outstanding work

Two previously approved live checks and their partial spend are recorded in `docs/live-validation.md`; cumulative spend is unknown. No paid audit calls were made. The supplied official scenarios and midday update are absent, and no comparative live evaluation or baseline results exist. Do not claim submission readiness until budget reconciliation, the real update and required measured evaluation are resolved. See `docs/audit.md` for the compliance matrix, audit findings and measured tests.

## Temporal projection decision

Reconstruct revision state from retained original rows and quotations at read time, rather than maintaining mutable intervals across every effective-time permutation. This keeps existing evidence and handles out-of-order, backdated and same-time corrections, at the cost of query work. Existing interval fields remain compatibility hints. A non-destructive migration adds cardinality and explicit, source-backed cancellation events. Single-valued is the legacy default; multi-valued attributes require explicit classification, and cancellation requires literal wording and an exact future timestamp. Correction cues and extraction are heuristic: their interpretation is not independently verified. See `docs/audit.md` for validation, measured latency and remaining blockers.
