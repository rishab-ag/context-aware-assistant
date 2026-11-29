# Decision log

## Diagnosis and requirements

Account managers report that relevant preferences disappear between sessions, long conversations dilute older evidence, and account details can be confused. These are problem reports, not proof of a specific cause. We retain original user and assistant messages with user/session identity and supplied business timestamps; we do not require a session to end before persistence. Naive timestamps are assumed UTC. The assignment's reply input limit is 8,000 tokens.

## Design choices

- SQLite stores scoped messages, account identities, structured facts and source links under the constructor directory. Composite user/session constraints and scoped queries isolate users. The rollback journal and five-second timeout avoid additional infrastructure. At 15 accounts over six months, repeated full-history counts, lexical scans, growing prompts and stale or ambiguous identity data are likely bottlenecks. Encryption, deletion policy, concurrent workloads and schema migration tooling need further work.
- The assistant stores the user message before external calls. A structured helper proposes source-quoted facts, accounts and stakeholder relationships. Deterministic checks reject unsupported ownership and quotations, but literal matching does not prove a fact's meaning. Explicit single-valued corrections are projected over recorded and effective time; disputed and multi-valued facts remain distinct. Different extracted attribute names can still cause a correction and its predecessor to appear simultaneously active.
- When complete user-scoped history fits, the assistant uses it without duplicating memories. Otherwise it combines structured evidence, user-scoped lexical raw evidence and recent context. This avoids requiring successful entity registration for every raw lookup, but lexical matching, ambiguous names, account boundaries, temporal reasoning and model grounding can still fail. Full-history separation among a user's accounts relies partly on model behavior.
- An extraction that is incomplete specifically because of `max_output_tokens` is recorded as deferred, with no partial memory committed and no automatic repeat of that message. The assistant continues with the existing context paths. This protects availability but leaves structured coverage incomplete. Other provider, budget, counting, storage and generation failures propagate.
- Provider counting covers the full reply request before generation and the actual reported input is checked afterward; a count failure or a mandatory request above 8,000 fails closed. Incomplete model responses are not successes. Helper calls have separate limits and telemetry. Count/generation discrepancies may be detectable only after a provider call.
- The baseline uses the same response model configuration and an independent database, with the largest contiguous recent cross-session history that fits. Whole-message binary search assumes token counts are monotonic. Each system retains its own replies.

## Alternatives and trade-offs

A history-only assistant is simpler and remains the baseline, but older evidence drops out under context pressure. A structured-only memory system is smaller at retrieval time but can lose evidence through extraction or entity-resolution errors. A vector store was deferred because it adds infrastructure and approximate retrieval before the lexical design is adequately evaluated. These are trade-offs, not demonstrated universal rankings. [SQLite foreign keys](https://www.sqlite.org/foreignkeys.html) and [OpenAI model documentation](https://developers.openai.com/api/docs/models/gpt-5.4-mini) informed the implementation.

## Measurement and outstanding work

The final 13.7 system and a compatible 13.6 baseline were evaluated in separate runs on one synthetic context-pressure probe: baseline 0/1 and proposed 1/1. Proposed extraction degraded on seven of nine calls. A prior five-scenario 13.3 comparison favored the baseline 4/5 versus 2/5; it is historical and is not part of 13.7 quality metrics. One synthetic result cannot establish general superiority. Reports, source fingerprints and cost details are preserved; see [results](docs/results-13.7.md).

The 11 remaining custom scenarios and holdout have not been evaluated on the final version. The official sample files and midday product update were not supplied, so their scenarios, implementation impact and evaluation cannot be claimed. The known estimated project API cost is $0.18562275; earlier unknown charges and provider billing remain unreconciled. Before paid tests, verify current pricing and available balance, obtain explicit approval, and use a spending guard. See [evaluation plan](docs/final-evaluation-plan.md).
