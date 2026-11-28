# Proposed architecture

This document describes a design, not implemented behavior. The foundation exposes only an interface that fails explicitly.

## Diagnosis and requirements

Session-only context loses durable preferences and stakeholder details. Dumping history competes for limited context and risks cross-account leakage and unsupported claims. Pilot needs durable evidence and correction history, account-aware recall, short-term continuity, and honest uncertainty. It must isolate users, survive restarts and abandoned sessions, use supplied timestamps, and stay under 8,000 input tokens for each reply. It should be measurable against the specified baseline, locally installable, and support up to 15 accounts over six months by design.

## Architecture

```mermaid
flowchart LR
    U[Harness] --> A[Assistant orchestration]
    A --> H[Raw conversation store]
    A --> E[Structured extraction]
    E --> M[Versioned memory and provenance]
    M --> R[Scoped SQL and FTS retrieval]
    H --> R
    R --> C[Budgeted context builder]
    A --> C
    C --> L[Configurable model]
    L --> A
    A --> T[Usage and latency telemetry]
```

## Write and read workflows

On each message, proposed orchestration durably stores the original turn with the supplied timestamp and user/session identity, independent of `end_session`. Extraction proposes structured entities and facts with references to original evidence; validation and account resolution precede storing versions. Corrections append versions, preserving source history and uncertainty. Exact transaction and retry semantics remain open.

For a reply, resolve the account from the current message and context; when ambiguous, clarify or avoid account-specific claims. Retrieve scoped relevant facts and evidence through structured queries and FTS5/BM25, include bounded recent turns, then assemble a budgeted prompt. Instruct the model to acknowledge missing evidence and validate output as feasible. Record reply tokens and separate helper usage. Retrieval, conflict resolution and grounding remain hypotheses until implemented and evaluated.

## Responsibilities and data model

Assistant coordinates sessions and per-turn persistence; configuration supplies model and credential environment-variable name. Memory components own extraction, entity resolution, storage, provenance, versioning and retrieval. A context builder accounts for every prompt component. The model client and tokenizer abstract provider-specific behavior; telemetry measures usage and latency. Baseline and evaluation remain independent of production retrieval.

Proposed entities: users; sessions keyed by `(user_id, session_id)`; ordered conversation turns belonging to sessions; accounts and stakeholders owned by users; fact versions associated with an account or user; evidence links from fact versions to source turns; and indexed searchable material. Constraints and queries must carry user identity through every join. Account ownership and uncertain/unassigned facts must be explicit. Exact schema, migrations and indexes are future work.

## Isolation and failure handling

Scope all reads and writes to user IDs and account IDs, use composite foreign keys where appropriate, and never retrieve another user's turns or facts. A session may switch accounts, so session identity alone is insufficient to determine account scope. Parameterize SQL. Unresolved identity, extraction failure, conflicting facts or missing evidence should cause a conservative response or clarification, never invented certainty. Preserve original turns despite helper failure and make retries idempotent where needed. Error propagation, recovery and concurrency require implementation and tests.

## Token budget

Use a tokenizer matching the selected provider and model, counting system instructions, all messages, evidence and current input. Reserve room for provider-specific overhead; trim lower-priority context deterministically and recount before every reply call. If mandatory content alone exceeds the cap or an accurate count is unavailable, fail safely or ask for a shorter input without an over-budget model call. Report the actual input count for the reply call; helper input/output and estimated cost are separate. Provider accounting and any non-model fallback contract remain open.

## Baseline and evaluation

Implement an independent baseline with the system prompt and newest conversation history across sessions, constrained to the same reply budget. Replay the three provided scenarios plus at least five custom scenarios, at least two probing anticipated weaknesses; include a scenario for the actual midday update. Evaluate probes with a documented LLM judge, and report per-scenario results, total token use and cost including helpers, and median reply latency for both systems. Preserve generated results and record commands, configuration and seeds; identify cases where the baseline matches or wins. No evaluation has run.

## Risks and open decisions

FTS can miss paraphrases; extraction and identity resolution can be wrong; stale or conflicting facts may be retrieved; prompt content can contain untrusted instructions; tokenizer accounting can diverge from provider accounting; and long histories can hurt latency and relevance. Choose a provider/tokenizer, evidence granularity, account ambiguity behavior, conflict and temporal semantics, retention and deletion policy, retry/idempotency, logging redaction, and judge reproducibility in later phases. The supplied samples and midday update are not available in this foundation.
