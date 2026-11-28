"""Verify context references against the requesting user's persisted evidence."""
from pilot.memory.retriever import RetrievalResult
from pilot.memory.schemas import Account
from pilot.memory.store import MemoryStore


def verify_context(store: MemoryStore, user_id: str, accounts: tuple[Account, ...], result: RetrievalResult, query: str = "") -> None:
    if result.user_id != user_id:
        raise ValueError("Retrieval result ownership mismatch")
    with store._connection() as conn:
        for account in accounts:
            row = conn.execute("SELECT name FROM accounts WHERE user_id=? AND account_id=?", (user_id, account.account_id)).fetchone()
            if account.user_id != user_id or row is None or row[0] != account.name:
                raise ValueError("Unowned or invalid account")
            for person in account.stakeholders:
                row = conn.execute("SELECT name FROM stakeholders WHERE user_id=? AND account_id=? AND stakeholder_id=?", (user_id, account.account_id, person.stakeholder_id)).fetchone()
                if row is None or row[0] != person.name:
                    raise ValueError("Unowned or invalid stakeholder")
        from pilot.memory.raw import explicit_names, passage_matches
        raw_names = explicit_names(query)
        if result.raw_name is not None and (len(raw_names) != 1 or raw_names[0].casefold() != result.raw_name.casefold()):
            raise ValueError("Raw account must be explicitly and unambiguously named")
        raw_variants = (result.raw_name,) if result.raw_name else ()
        matched = [a for a in accounts if result.raw_name and result.raw_name.casefold() in {n.casefold() for n in (a.name, *a.aliases)}]
        if len(matched) == 1:
            raw_variants = (matched[0].name, *matched[0].aliases)
        ids = {a.account_id for a in accounts}
        for evidence in result.evidence:
            raw = evidence.account_id == "" and result.raw_name is not None and evidence.retrieval_method == "fts_message"
            if not raw and evidence.account_id not in ids:
                raise ValueError("Evidence account is outside resolved scope")
            if evidence.stakeholder_id is not None and conn.execute("SELECT 1 FROM stakeholders WHERE user_id=? AND account_id=? AND stakeholder_id=?", (user_id, evidence.account_id, evidence.stakeholder_id)).fetchone() is None:
                raise ValueError("Evidence stakeholder is outside resolved scope")
            structured = evidence.retrieval_method in ("structured", "fts_memory")
            if structured:
                memory = conn.execute("SELECT subject, attribute, value, stakeholder_id, cardinality FROM memories WHERE user_id=? AND account_id=? AND memory_id=?", (user_id, evidence.account_id, evidence.evidence_id)).fetchone()
                if memory is None or evidence.text != f'{memory[0]}: {memory[1]} = {memory[2]}' or evidence.stakeholder_id != memory[3] or evidence.cardinality != memory[4]:
                    raise ValueError("Evidence memory is not owned or does not match")
            if evidence.cancellation_source is not None:
                cancellation = evidence.cancellation_source
                from pilot.memory.store import _timestamp
                link = conn.execute("SELECT c.quote,m.content FROM memory_cancellations c JOIN messages m ON m.user_id=c.user_id AND m.message_id=c.message_id WHERE c.user_id=? AND c.account_id=? AND c.memory_id=? AND c.message_id=? AND c.recorded_at=? AND m.role='user'", (user_id, evidence.account_id, evidence.evidence_id, cancellation.message_id, _timestamp(cancellation.timestamp))).fetchone()
                if not structured or link is None or link[0] != cancellation.quote or not cancellation.quote or cancellation.quote not in link[1]:
                    raise ValueError("Cancellation source is not owned or does not match")
            if raw and (evidence.role != "user" or not any(passage_matches(evidence.text, name) for name in raw_variants)):
                raise ValueError("Raw evidence does not explicitly identify the account")
            if not evidence.sources:
                raise ValueError("Evidence has no source")
            for source in evidence.sources:
                row = conn.execute("SELECT content, role, timestamp FROM messages WHERE user_id=? AND message_id=?", (user_id, source.message_id)).fetchone()
                from pilot.memory.store import _timestamp
                if row is None or not source.quote or source.quote not in row[0] or _timestamp(source.timestamp) != row[2]:
                    raise ValueError("Evidence source is not owned or does not match")
                if structured:
                    link = conn.execute("SELECT quote FROM memory_sources WHERE user_id=? AND memory_id=? AND message_id=?", (user_id, evidence.evidence_id, source.message_id)).fetchall()
                    if row[1] != "user" or not any(source.quote in x[0] for x in link):
                        raise ValueError("Evidence source is not linked to memory")
                elif evidence.text != source.quote or evidence.role != row[1]:
                    raise ValueError("Conversation evidence does not match source")
