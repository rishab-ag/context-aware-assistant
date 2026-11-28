# Decision log

## Diagnosis

Pilot's current session-only context loses information between sessions. Unselective history can crowd out relevant facts, increase cost, mix accounts and leave an LLM to invent missing details. These are reported user problems, not measured results for this design.

## Decisions and hypotheses

- Use SQLite under `data_dir` for local durable state; original conversation turns remain evidence. Persist on each turn so closing a session is not required for durability. Actual retention and deletion rules remain open.
- Plan versioned structured facts linked to source turns, account-scoped SQL and FTS5/BM25 retrieval, plus recent conversation. This is a hypothesis about improved recall and cost; evaluation must test it. Corrections should retain prior versions rather than overwrite evidence.
- Keep business time supplied by the harness; scope sessions by user and all retrieval by user. Account identity and ambiguity require explicit handling rather than guessing.
- Use a configurable model and API-key environment variable, and enforce the 8,000-token limit for every reply call. Count helper usage and costs separately. The provider and reliable token-counting method are open.
- Keep deterministic orchestration; use an LLM for structured extraction and grounded generation. The LLM output needs validation; failure must not manufacture facts.

## Alternatives

Session-only or cross-session recency alone is simpler, but can bury old important facts; cross-session recency remains the required baseline. Full historical context increases cost and eventually exceeds the cap. A vector store could support semantic recall, but introduces complexity and operational choices before lexical and structured retrieval have been evaluated. Sources and empirical comparisons remain to be added when these alternatives are studied.

## Assumptions and trade-offs

Assume the manager supplies account identity in messages or follow-ups: otherwise the system should seek clarification or limit retrieval. If this is false, stronger entity resolution and an explicit account selection mechanism will be needed. Assume a single local process initially; if concurrent writers are expected, transactional coordination and load testing will be needed. Treat account facts as potentially changing: version them with provenance, and resolve conflicting or uncertain facts conservatively. If the product requires different retention or deletion policies, revise storage accordingly.

At 15 accounts over six months, retrieval relevance and growing evidence/context are likely to constrain quality before SQLite storage capacity; this is unverified. Measure recall, latency, database size and context consumption before scaling indexes or retrieval. The midday update and its effect are unknown; incorporate and record it when supplied.

## Persistence implementation

SQLite stores users, composite user/session keys and original messages under `data_dir`; message IDs break timestamp ties and support future evidence references. Every write commits independently, and failures roll back. All message reads and status updates require user scope; a composite foreign key enforces ownership at the database layer. User messages are pending until explicitly marked processed or failed. Retention and deletion remain undecided.

Assume naive timestamps are UTC; normalize aware times to UTC at microsecond precision. If input timestamps are local but naive, require timezone-aware inputs or explicit timezone metadata. Identical lifecycle retries are accepted, but conflicting lifecycle events are rejected rather than silently overwriting history. No rule currently prohibits writes after session end: later orchestration must decide whether delayed messages are valid.

Keep SQLite's default rollback journal and use a five-second busy timeout: simple local access does not yet justify WAL checkpoints and sidecars. If concurrent access becomes a measured bottleneck, evaluate WAL, checkpointing and workload-specific locking. No schema version/migration system has been implemented. `chat()` now commits user input before external calls.

## Responses client

Use the official OpenAI SDK with provider-side input counting and identical input-bearing fields in the count and generation requests. Reply preflight counts above 8,000 fail before generation; actual reported overruns fail afterward. Helper calls have separate purposes and no reply cap. Disable provider response storage and hidden conversation state; use explicit messages. Pin the SDK because strict Pydantic schema conversion currently uses a private helper. The integration is mock-tested; live model compatibility and whether preflight and actual counts agree remain unverified.

Record metadata without prompts, with configured per-million-token rates and provider usage; missing prices, cached usage or token-count request overhead produce unknown cost. Disable SDK retries and bound application retries for transient failures; remote processing after a timeout can make retry cost unknowable. The count endpoint adds latency and may be unavailable for some models; failure closes the gate.

## Extraction candidates

A single structured helper call proposes atomic facts, preferences, stakeholders, events and commitments. The original stored user message supplies the source ID, exact quotation and recorded time; assistant messages and previous conversation are context, not source evidence. Locally reject missing quotes, recognizable question-only assertions and unsupported effective timestamps. Quote presence is not semantic entailment: candidates must not be treated as verified memories. Input context and relevant identities are bounded; a single overlong source is rejected rather than partially processed.

Known accounts and contacts are supplied as user-tagged snapshots. Reject snapshots tagged for a different user, but a future authenticated identity store must establish ownership and provenance; this phase cannot independently verify caller-supplied identities. Resolve exact names or aliases and use the latest uniquely matching prior user context; never fuzzy-merge similar names. Ambiguity remains explicit. New names are proposed, not persisted. Plans and past events have distinct event status; date-only evidence does not invent an effective timestamp. Temporary candidates are allowed because they are explicitly requested, while future policy determines retention. Mocked tests do not establish extraction accuracy or prompt-injection resistance; a later live extraction attempt failed with HTTP 429.

## Transactional memories

Persist source-linked accounts, aliases, account-scoped stakeholders and memory versions with composite ownership constraints. Load identities from the database when invoking extraction. Memory writes, decision records and source processing status commit together; repeated processing returns stored decisions, while identical messages with different IDs add provenance. Reject unsupported IDs, ambiguous entities, missing quotes and values absent as literal word-boundary matches. These checks do not establish semantic truth; extraction remains model-proposed.

Use exact normalized keys for deduplication and conflict detection. Retain separate attributes, temporary claims and tentative claims; append events, commitments and deadlines. Explicit correction cues supersede a confirmed durable matching slot; otherwise differing confirmed durable values become disputed. Cue matching is a heuristic, not semantic verification. Dates are not invented: unknown effective times remain null, while point-in-time availability defaults to the recorded timestamp. Future-effective corrections preserve the prior value until effective; recorded time gates what was knowable. This limited implementation does not fully reconstruct multiple overlapping future corrections or out-of-order conflict transitions; retain and evaluate these cases before production use.

## Containerization

Use one non-root Python 3.12 slim container with SQLite and a named `/data` volume. The application continues to require explicit `data_dir`; using another path will not persist across container removal. A build-time FTS5 check detects an unsuitable SQLite build early. Pin the base image digest and Docker Python dependencies; hashes and an SBOM remain future hardening. Include tests in the same image for a simple take-home workflow, accepting extra image size. Existing volumes or bind mounts may require UID 10001 permissions. Environment variables are runtime configuration rather than a dedicated secret store. No server, exposed port or separate database is added.

## Runtime configuration and live validation

An explicit runtime initializer loads an optional `.env` without overwriting process environment, chooses a model from `PILOT_MODEL` or `PILOT_LIVE_MODEL`, and initializes both databases under a configurable `data_dir`. Native defaults to `data`; Compose defaults to `/data`. The mandatory harness constructor remains unchanged. Pricing is never hardcoded: all three rates must be explicitly configured or cost remains unknown. Native and Docker configuration presence was checked without displaying credentials. Live input token counting succeeded, but generation attempts received HTTP 429; no successful live output or actual generation cost can be claimed.

## Approved live checks

Two explicitly approved `gpt-5.4-mini` live tests passed with retries disabled; their provider usage and estimated generation cost are recorded in `docs/live-validation.md`. All further development uses mocked responses unless explicitly authorized. Earlier failed requests have unknown usage or cost, so total project spend is not established.

## Account-aware retrieval

Use persisted FTS5 indexes plus structured SQL and bounded recent context; populate and update indexes transactionally. Apply ownership, temporal and account scoping before temporary scoped BM25 ranking so other users do not influence scores. Refuse ambiguous identities and only expose explicitly single-account raw sentences. Use literal scope matching for temporary preferences and label their unknown expiry. These choices favor isolation and traceability over recall: lexical paraphrases, pronouns and mixed-account statements can be missed. A local six-month synthetic benchmark is in `benchmarks/retrieval.py`; it measures latency, not clinical or product quality. No model calls were made.

## Context engineering

Use a deterministic, account-scoped context builder with whole-item selection and source/status metadata. Prefer applicable durable preferences and relevant facts over recency; preserve the retriever's order inside categories. Merge equivalent evidence without losing source references. Approximate local token counts reduce provider calls, but are not a safety boundary. Count the complete request through the existing client and remove lower-priority items in bounded batches; reject mandatory content that exceeds the cap. Generation independently rechecks the request and actual reported usage, trading an additional count for safety against changed input. The count endpoint may fail or have unknown cost. The prompt treats evidence as untrusted and explicitly separates uncertainty, planned events and assistant history, but mocked tests cannot establish model compliance. Account ownership and retrieval user scope remain caller obligations; orchestration has not been implemented. No live calls were made in this phase.

## End-to-end orchestration

Commit each user turn before provider requests; reject chats in ended sessions to keep lifecycle behavior explicit. One structured helper combines memory extraction and query analysis; exact user-owned identities and source quotations constrain its proposals. Retry no more than one old pending turn per chat and no more than twice automatically per message; failures propagate and original evidence remains. Memory writes commit before generation, and partial responses are never saved. The context builder verifies the retrieval owner, account and source references against SQLite. Per-turn duration is recorded without content. Keep both whole-request context counting and the immediate generation preflight to guard against changes between them; actual provider input usage is authoritative. These choices add latency and count requests, and do not prove the model's interpretation correct. No paid Phase 8 calls were made; no live answer-quality claim is made.

## Recency baseline

Implement the brief's cross-session baseline with its own message and telemetry databases and the same configuration and provider client as Pilot. Use a contiguous newest-first window of whole messages, sent chronologically with timestamps, and retain the baseline's own responses. Exact provider counts and binary search fill the window, assuming adding complete messages does not reduce token count; recount immediately before generation. This uses more count requests than a local approximation but avoids artificially reducing baseline history, at the cost of latency and unknown counting-request cost. Oversized mandatory input fails without generation. Evaluation remains unimplemented and no paid Phase 9 calls were made.

## Evaluation framework

Replay the same validated scenario events independently per system; retain failures, pending probes, own responses and source hashes. Use a blinded structured judge plus deterministic assertions, with unassessed results reported explicitly. Judge evidence is limited to the same user's prior scenario text. Success denominators include failed and unassessed probes; leakage and hallucination rates disclose their assessed denominators. Source-quote Recall@K is reported only when both annotations and retrieval observations exist. Synthetic scenario expectations are authored, not independently reviewed; no official samples or midday update were available.

Dry run is the default. For approved live execution, require explicit input/output prices, a conservative token-count request charge bound, total budget, and bounded input/output/retry settings. Reserve the maximum before every provider attempt, retaining it after failures or timeouts, and stop on missing usage. The scope-wide estimate can be higher than actual spend and relies on configured provider pricing and count margins; it cannot guarantee the final bill. Mocked checks do not demonstrate answer quality, and no paid evaluation was executed.
