# Architecture

SQLite persistence, session lifecycle, a standalone OpenAI Responses client, extraction candidates, and a transactional memory manager are implemented. Retrieval ranking, context construction, assistant orchestration and evaluation remain proposed.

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

The storage API commits each inserted original turn with the supplied timestamp and user/session identity, independent of `end_session`. `chat()` is not implemented; when it is, it must commit the user message before external calls. Extraction proposes structured entities and facts with references to original evidence; validation and account resolution precede storing versions. Corrections append versions, preserving source history and uncertainty. Exact transaction and retry semantics remain open.

For a reply, resolve the account from the current message and context; when ambiguous, clarify or avoid account-specific claims. Retrieve scoped relevant facts and evidence through structured queries and FTS5/BM25, include bounded recent turns, then assemble a budgeted prompt. Instruct the model to acknowledge missing evidence and validate output as feasible. Record reply tokens and separate helper usage. Retrieval, conflict resolution and grounding remain hypotheses until implemented and evaluated.

## Responsibilities and data model

Assistant coordinates sessions and per-turn persistence; configuration supplies model and credential environment-variable name. Memory components own extraction, entity resolution, storage, provenance, versioning and retrieval. A context builder accounts for every prompt component. The model client and tokenizer abstract provider-specific behavior; telemetry measures usage and latency. Baseline and evaluation remain independent of production retrieval.

Proposed entities: users; sessions keyed by `(user_id, session_id)`; ordered conversation turns belonging to sessions; accounts and stakeholders owned by users; fact versions associated with an account or user; evidence links from fact versions to source turns; and indexed searchable material. Constraints and queries must carry user identity through every join. Account ownership and uncertain/unassigned facts must be explicit. Users, composite-keyed sessions and messages are implemented, with indexes for scoped session, recent and pending-message queries. Integer message IDs provide stable insertion order for timestamp ties and a future source-reference key. Accounts, source-linked fact versions and lookup indexes are now implemented; a general migration framework remains future work.

## Isolation and failure handling

Scope all reads and writes to user IDs and account IDs, use composite foreign keys where appropriate, and never retrieve another user's turns or facts. A session may switch accounts, so session identity alone is insufficient to determine account scope. Parameterize SQL. Unresolved identity, extraction failure, conflicting facts or missing evidence should cause a conservative response or clarification, never invented certainty. Preserve original turns despite helper failure and make retries idempotent where needed. Error propagation, recovery and concurrency require implementation and tests.

## Token budget

Use a tokenizer matching the selected provider and model, counting system instructions, all messages, evidence and current input. Reserve room for provider-specific overhead; trim lower-priority context deterministically and recount before every reply call. If mandatory content alone exceeds the cap or an accurate count is unavailable, fail safely or ask for a shorter input without an over-budget model call. Report the actual input count for the reply call; helper input/output and estimated cost are separate. Provider accounting and any non-model fallback contract remain open.

## Baseline and evaluation

Implement an independent baseline with the system prompt and newest conversation history across sessions, constrained to the same reply budget. Replay the three provided scenarios plus at least five custom scenarios, at least two probing anticipated weaknesses; include a scenario for the actual midday update. Evaluate probes with a documented LLM judge, and report per-scenario results, total token use and cost including helpers, and median reply latency for both systems. Preserve generated results and record commands, configuration and seeds; identify cases where the baseline matches or wins. No evaluation has run.

## Risks and open decisions

FTS can miss paraphrases; extraction and identity resolution can be wrong; stale or conflicting facts may be retrieved; prompt content can contain untrusted instructions; tokenizer accounting can diverge from provider accounting; and long histories can hurt latency and relevance. Choose a provider/tokenizer, evidence granularity, account ambiguity behavior, conflict and temporal semantics, retention and deletion policy, retry/idempotency, logging redaction, and judge reproducibility in later phases. The supplied samples and midday update are not available in this foundation.

## Implemented storage semantics

`pilot.sqlite3` is created under `data_dir`; each operation opens a connection, enables foreign keys, commits successful writes, explicitly rolls back failures and closes the connection. The composite session foreign key prevents a message from referencing another user's session. Queries and status updates always require a user ID. Message content is never updated through the API. Message IDs are globally increasing insertion sequence numbers; histories sort by normalized timestamp and then message ID. Recent history is newest first. Each insert is separate, including identical content.

Naive datetimes are assumed to represent UTC; aware datetimes are normalized to UTC. Both are stored as fixed-width ISO 8601 with microseconds and `+00:00`, making lexical order chronological. If the caller intended a naive local time, its instant cannot be recovered; callers should supply aware datetimes when local timezone matters. No system clock is used for business time.

Starting a session atomically creates its user if necessary. A repeated identical start for an open session and an identical end are idempotent; conflicting starts, reopening an ended session, conflicting end times and unknown sessions raise `ValueError`. The storage layer does not currently restrict messages by session ended state or timestamp. It accepts `pending`, `processed` and `failed` statuses, with `pending` as the default; only user messages are selected for processing or status changes. Existing messages cannot be edited through this API.

SQLite's default rollback journal is retained: this local, initially single-process workload does not yet justify WAL's extra sidecar/checkpoint and deployment considerations. A five-second SQLite busy timeout allows transient lock contention to clear, but a sustained conflict still raises an error. WAL and concurrent writers should be evaluated with measurements if concurrency becomes a requirement. No schema migration system or at-rest encryption is implemented.

## Responses client and telemetry

The client takes a configured model and API-key environment variable, output limit, timeout, bounded retry settings and optional per-million-token pricing. The SDK is pinned to a version whose Responses input-token and generation methods are present; its strict-schema conversion helper is private and therefore must be reviewed when upgrading. `generate_text` is the user-facing operation; structured generation takes an explicit helper purpose and validates the returned JSON with the supplied Pydantic model.

Before every call, a deep-copied request containing model, instructions, all text messages, disabled truncation and any structured schema is sent to the provider input-token endpoint. Generation receives the same input-bearing fields, plus `store=False` and the output limit; it uses no conversation ID, response ID, tools or hidden provider context. Reply calls over 8,000 are refused before generation. Missing or failed counts fail closed. Actual reported usage is required, checked against the limit and returned; an actual overrun is an error even after a successful preflight. A mismatch below the cap is recorded and exposed, not silently replaced. Helper calls are separately classified and exempt from the reply limit. The layer does no truncation.

`telemetry.sqlite3` contains model, purpose, token counts, elapsed monotonic time, success, estimated cost, retry count and usage source. It records no prompt, output or credentials. Generation cost uses configured per-million-token input, cached input and output prices and actual usage; missing price or cached/other usage yields unknown. Token-count requests are separate operations with provider preflight counts, not actual generation usage; their own overhead and price are not reported by this integration and are unknown. Retry attempts that fail without provider usage also have unknown cost. The SDK's automatic retries are disabled; application retries are bounded with exponential backoff for rate limits, network errors and server errors. A timed-out generation may have been processed remotely, so retry cost can be unknown.

The optional live test was attempted with explicit opt-in but generation returned HTTP 429. Model support for token counting, strict JSON schema and provider accounting still needs validation with an actual account. No `Assistant.chat()` integration exists yet.

## Extraction and identity candidates

`MemoryExtractor` loads an existing user message by user ID and message ID, and reads at most eight earlier messages from the same user/session by insertion sequence, with a 12,000-character history cap by default. Oversized source messages and identity payloads fail rather than truncate evidence. It selects identity candidates mentioned by exact account names, aliases or stakeholder names in the current message or prior user messages. Known identity objects are supplied by a trusted caller, not loaded from an identity database: their owner field is checked, but ownership cannot yet be independently authenticated. Caller-supplied identity names, aliases and stakeholder memberships must themselves come from an authorized, reliable source.

One structured helper request contains delimited JSON data and instructions to treat conversation and identities as untrusted, distinguish user assertions from assistant output and questions, retain uncertainty, scope and event state, and quote the original user message. Each proposal is Pydantic-validated, checked for an exact substring in that original message, and conservatively rejected when the quote is in a question or crosses sentence boundaries. These checks do **not** prove that the quoted text entails the proposed value, role, account or status; model inference and prompt injection remain risks. Extraction outputs are reviewable candidates, not verified facts; extraction itself writes no memory or entity and does not change processing status.

The resolver matches account names and aliases exactly rather than fuzzily. It gives explicit source references priority and uses the most recent relevant user turn only when a model-proposed account is supported uniquely by context. Shared aliases or conflicting explicit references remain ambiguous. Explicit new names are proposed as `new`, without assigning an ID or creating an entity. Stakeholder IDs are linked only by exact name, alias or role within a resolved account; shared matches are ambiguous. A new name in a question is not emitted as an assertion when the conservative question check recognizes it. A source quote can still be semantically misleading; identity ownership and true account relevance require future verification.

Candidates retain the original message ID, exact quote and stored timestamp. `effective_at` is accepted only if a complete timezone-aware ISO timestamp appears in the quote; date-only statements remain in the value without a fabricated time. Event status is `planned`, `occurred`, `unknown`, or null for non-events. Temporary candidate extraction is supported alongside durable facts; downstream retention remains undecided. Provider and validation errors propagate without modifying message evidence. Helper counting and generation use the existing telemetry; a provider call may be recorded as successful even when local grounding rejects its proposals. Optional live extraction was attempted with explicit opt-in but generation returned HTTP 429.

## Transactional memory manager

`MemoryManager` adds SQLite tables for accounts, account aliases, account-scoped stakeholders, memories, source quotations, processing markers and decision records. Composite foreign keys bind accounts, stakeholders, messages and memories to the same user; stakeholders are bound to one account. Identity snapshots come from persisted records using `identities(user_id)`. `extract_and_process` supplies these snapshots to the existing extractor and then applies its result; model work happens before acquiring the write transaction. Aliases require a user-owned source quotation naming both the owned account and alias; the caller is responsible for confirming the relationship. Stakeholder aliases and identity merges are not implemented.

`process` begins an immediate transaction, rechecks the user-owned source, source ID, recorded timestamp, quotation, recognizable questions, literal value, supported memory type, optional timestamp and identity ownership. New account names require a confirmed candidate and an explicit quote. Stakeholder preferences require a stakeholder already recorded for that account. Each ignored candidate is rolled back to a savepoint; accepted changes, decisions and processed status commit together. An exception rolls everything back and leaves the source eligible for retry. A durable marker returns the original decisions for repeated processing of that message; separate messages can add provenance to an equivalent memory. The checks do not establish semantic entailment. Outputs are evidence-linked model proposals, not independently verified business facts.

Normalized exact subject, type, attribute, scope and value comparisons drive decisions. Equivalent assertions deduplicate and link the new source. Different attributes are retained independently (`MERGE`). A conflicting confirmed durable value is marked disputed along with the prior version unless a correction cue appears in the quote; a cue can supersede an active confirmed durable version. Temporary or tentative assertions do not supersede durable confirmed memories. Events, commitments and deadlines append. This intentionally simple cue and exact-key approach cannot reliably detect every correction or semantic contradiction; a cue can also be misleading. Source review and improved conflict semantics remain necessary before treating these as authoritative facts.

Business timestamps are supplied by source messages; no system clock is used. `recorded_at` is source time, `effective_at`/`valid_from` are retained only when explicitly supported, and `valid_to` and `changed_recorded_at` retain the correction's effective and recorded times. Unknown effective times stay null; for a point-in-time query the record becomes available at its recorded time. `as_of` filters knowledge by recorded time and validity, hides later correction metadata and evidence, and interprets lifecycle at the requested time. Future-effective replacements leave the prior value visible until their effective time. This is a limited bitemporal implementation, not a general temporal database: overlapping scheduled corrections, out-of-order processing and conflict history beyond one lifecycle transition per version require further design. Unknown-expiry temporary facts remain explicitly temporary without a fabricated expiry.

## Container execution

One digest-pinned Python 3.12 slim image installs runtime requirements and a pinned Docker test dependency set before copying source for layer caching. It runs as UID/GID 10001 with no ports or network service. A Compose named volume mounts at `/data`; callers must explicitly pass that path or a subdirectory as `data_dir` for both application and telemetry persistence. An empty new volume inherits the image directory's ownership; existing volumes and bind mounts may require separate host-side permission setup. Compose forwards named runtime environment variables; no API key is used as a build argument or embedded in the image. Docker's environment variables are not a dedicated secrets store.

The image checks SQLite FTS5 during build, includes pytest, and defaults to deterministic tests using temporary directories. Python commands, a shell, and a future evaluation module can be run as one-off containers. `docker compose down` retains the volume; `down -v` deletes it. The base digest and dependency versions are pinned but artifacts are not hash-locked, and the image includes test dependencies rather than separating runtime and test images. Docker does not implement retrieval or assistant orchestration.

## Runtime initialization

`python -m pilot.runtime` or `initialize_runtime()` explicitly loads an optional `.env` with python-dotenv, preserving variables already present in the environment. It accepts `PILOT_MODEL` or the legacy `PILOT_LIVE_MODEL`, and the environment variable named by `PILOT_API_KEY_ENV` (default `OPENAI_API_KEY`). It initializes the application, memory schema and telemetry databases without a model request. `PILOT_DATA_DIR` selects storage; native execution defaults to `data`, while Compose supplies `/data` unless overridden. The assignment's explicit `Assistant(data_dir, config)` contract is unchanged. Optional configured pricing requires all three rates; missing pricing remains unknown. Compose forwards optional `.env` values at runtime and does not copy the file into the image.

Live validation reached the input-token endpoint but both existing opt-in generation tests failed with provider HTTP 429 after bounded retries. The provider returned no successful generation usage, so successful structured extraction, preflight-to-actual comparisons, and actual cost accounting remain unverified.
