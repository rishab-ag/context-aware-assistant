"""Public assistant interface and synchronous per-turn orchestration."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import time
import json
from pathlib import Path
from hashlib import sha256
from dataclasses import asdict

from pilot.context.builder import ContextBuilder
from pilot.context.history import INSTRUCTIONS as HISTORY_INSTRUCTIONS, full_history_content
from pilot.llm.client import MAX_REPLY_INPUT_TOKENS
from pilot.config import parse_config, environment_config
from pilot.llm.client import ResponsesClient, InvalidResponseError, IncompleteResponseError
from pilot.memory.extractor import ExtractionError
from pilot.memory.raw import account_names, retrieve_raw
from pilot.memory.entity_resolver import _contains, _mentioned
from pilot.memory.extractor import MemoryExtractor
from pilot.memory.manager import MemoryManager
from pilot.memory.ownership import verify_context
from pilot.memory.retriever import MemoryRetriever, RetrievalRequest
from pilot.memory.store import MemoryStore, _timestamp
from pilot.telemetry import Telemetry


@dataclass
class Reply:
    text: str
    input_tokens: int


class Assistant:
    def __init__(self, data_dir: str, config: dict | None = None) -> None:
        self._config = parse_config(config)
        self._data_dir = data_dir
        self._diagnostics = bool(config and config.get("synthetic_diagnostics", False))
        self._store = MemoryStore(data_dir)
        self._memory = MemoryManager(self._store)
        self._retriever = MemoryRetriever(self._store)
        self._telemetry = Telemetry(data_dir)
        with self._store._connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS extraction_retries (user_id TEXT NOT NULL, message_id INTEGER NOT NULL, attempts INTEGER NOT NULL, PRIMARY KEY(user_id,message_id), FOREIGN KEY(user_id,message_id) REFERENCES messages(user_id,message_id))")
            columns = {r[1] for r in conn.execute("PRAGMA table_info(extraction_retries)")}
            if "failure_reason" not in columns:
                conn.execute("ALTER TABLE extraction_retries ADD COLUMN failure_reason TEXT")
        self._llm = None

    def _client(self):
        if self._llm is None:
            if self._config is None:
                self._config = environment_config()
            self._llm = ResponsesClient(self._data_dir, self._config)
        return self._llm

    @staticmethod
    def _validate(user_id: str, session_id: str, ts: datetime) -> None:
        if not isinstance(user_id, str) or not user_id.strip() or not isinstance(session_id, str) or not session_id.strip() or not isinstance(ts, datetime):
            raise ValueError("Non-empty user and session IDs and a datetime are required")

    def start_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        self._validate(user_id, session_id, ts)
        self._store.start_session(user_id, session_id, ts)

    def _identities_at(self, user_id, ts):
        with self._store._connection() as conn:
            return self._retriever._identities(conn, user_id, _timestamp(ts))

    def _diagnose(self, event, **details):
        if self._diagnostics:
            with (Path(self._data_dir) / "synthetic-diagnostics.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({"event": event, **details}, default=str, ensure_ascii=False) + "\n")

    def _process(self, user_id, source, extractor):
        result = extractor.extract(user_id, source.message_id, self._identities_at(user_id, source.timestamp))
        decisions = self._memory.process(user_id, source.message_id, result)
        self._diagnose("extraction", message_id=source.message_id, validated=result.model_dump(mode="json"), decisions=[asdict(d) for d in decisions])
        return result

    def _defer_oversized_extraction(self, user_id, message_id, exc):
        if exc.reason != "max_output_tokens":
            raise exc
        with self._store._connection() as conn:
            conn.execute("INSERT INTO extraction_retries(user_id,message_id,attempts,failure_reason) VALUES(?,?,2,?) ON CONFLICT(user_id,message_id) DO UPDATE SET attempts=2,failure_reason=excluded.failure_reason", (user_id, message_id, exc.reason))
        item = {"message_id": message_id, "operation": "extraction", "reason": exc.reason}
        self._last_degradations.append(item)
        self._diagnose("extraction_deferred", **item)

    def chat(self, user_id: str, session_id: str, message: str, ts: datetime) -> Reply:
        self._validate(user_id, session_id, ts)
        if not isinstance(message, str) or not message.strip():
            raise ValueError("A non-empty message is required")
        started = time.monotonic()
        self._last_degradations = []
        success = False
        try:
            # Check lifecycle and insert together. No external request precedes this commit.
            with self._store._connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                session = conn.execute("SELECT started_at, ended_at FROM sessions WHERE user_id=? AND session_id=?", (user_id, session_id)).fetchone()
                stamp = _timestamp(ts)
                if session is None or session[1] is not None or stamp < session[0]:
                    raise ValueError("Session does not exist, has ended, or message precedes session start")
                cursor = conn.execute("INSERT INTO messages(user_id,session_id,role,content,timestamp,processing_status) VALUES (?,?,?,?,?,?)", (user_id, session_id, "user", message, stamp, "pending"))
                message_id = cursor.lastrowid
            client = self._client()
            observer = (lambda value: self._diagnose("validated_extraction", response=value.model_dump(mode="json"))) if self._diagnostics else None
            extractor = MemoryExtractor(self._store, client, observer=observer)
            # Retry at most one prior failed/pending turn, ordered by business time.
            with self._store._connection() as conn:
                row = conn.execute("SELECT m.message_id FROM messages m LEFT JOIN extraction_retries r ON r.user_id=m.user_id AND r.message_id=m.message_id WHERE m.user_id=? AND m.role='user' AND m.processing_status='pending' AND m.message_id!=? AND m.timestamp<=? AND COALESCE(r.attempts,0)<2 ORDER BY m.timestamp,m.message_id LIMIT 1", (user_id, message_id, stamp)).fetchone()
                if row:
                    conn.execute("INSERT INTO extraction_retries(user_id,message_id,attempts) VALUES(?,?,1) ON CONFLICT(user_id,message_id) DO UPDATE SET attempts=attempts+1", (user_id, row[0]))
            if row:
                try:
                    self._process(user_id, self._store.get_message(user_id, row[0]), extractor)
                except IncompleteResponseError as exc:
                    self._defer_oversized_extraction(user_id, row[0], exc)
                except (InvalidResponseError, ExtractionError) as exc:
                    self._diagnose("extraction_failed", message_id=row[0], error=type(exc).__name__)
            source = self._store.get_message(user_id, message_id)
            try:
                extraction = self._process(user_id, source, extractor)
            except IncompleteResponseError as exc:
                self._defer_oversized_extraction(user_id, message_id, exc)
                extraction = None
            except (InvalidResponseError, ExtractionError) as exc:
                self._diagnose("extraction_failed", message_id=message_id, error=type(exc).__name__)
                extraction = None
            history = [m for m in self._store.recent_history(user_id, 2**63 - 1)
                       if m.message_id < message_id and _timestamp(m.timestamp) <= stamp]
            payload = full_history_content(message, history)
            complete = [{"role": "user", "content": payload}]
            full_count = client.count_text_input(HISTORY_INSTRUCTIONS, complete)
            if full_count <= MAX_REPLY_INPUT_TOKENS:
                self._last_full_history = [m.content for m in reversed(history) if m.role == "user"]
                self._last_retrieval = None
                request = {"model": client.config.model, "instructions": HISTORY_INSTRUCTIONS, "input": complete,
                           "truncation": "disabled", "max_output_tokens": client.config.max_output_tokens, "store": False}
                fingerprint = sha256(json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
                self._diagnose("context_mode", mode="full_history", reason="complete_history_fits", input_tokens=full_count,
                               history_message_ids=[m.message_id for m in reversed(history)], request_sha256=fingerprint)
                response = client.generate_text(HISTORY_INSTRUCTIONS, complete)
                self._store.add_message(user_id, session_id, "assistant", response.text, ts, processing_status="processed")
                success = True
                return Reply(response.text, response.input_tokens)
            self._last_full_history = None
            self._diagnose("context_mode", mode="retrieval", reason="complete_history_exceeds_limit", input_tokens=full_count)
            accounts = self._identities_at(user_id, ts)
            analysis = extraction.analysis if extraction else None
            references = [ref for ref in (analysis.account_references if analysis else []) if ref and _contains(message, ref)]
            explicit = _mentioned(message, accounts)
            unknown = any(not any(_contains(a.name, ref) or any(_contains(alias, ref) for alias in a.aliases) for a in explicit) for ref in references)
            selected = explicit
            status = "resolved" if selected and not unknown else "unresolved"
            if unknown:
                selected, status = [], "unresolved"
            elif not explicit and analysis and analysis.intent == "follow_up" and not references:
                history = self._store.prior_session_messages(user_id, session_id, message_id, 8)
                for prior in reversed(history):
                    if prior.role == "user":
                        matches = _mentioned(prior.content, accounts)
                        if matches:
                            selected = matches
                            status = "resolved" if len(matches) == 1 else "ambiguous"
                            break
            # Shared names cannot be resolved just from the name. Explicitly named
            # distinct accounts may be compared, but are not a unique follow-up.
            if len(selected) > 1 and any(a.name.casefold() == b.name.casefold() for i,a in enumerate(selected) for b in selected[i+1:]):
                status = "ambiguous"
            people = tuple(p.stakeholder_id for a in selected for p in a.stakeholders if any(_contains(message, n) for n in (p.name, *p.aliases, *p.roles)))
            if len(people) > 1 and len(selected) == 1:
                status = "ambiguous"
            req = RetrievalRequest(user_id=user_id, session_id=session_id, query=message if len(message) <= 10000 else "",
                account_ids=tuple(a.account_id for a in selected), stakeholder_ids=people,
                intent=analysis.intent if analysis else "", topics=tuple(analysis.topics) if analysis else (),
                as_of=ts, historical=analysis.historical if analysis else False, entity_status=status,
                temporary_scope=analysis.temporary_scope if analysis and analysis.temporary_scope and _contains(message, analysis.temporary_scope) else None)
            result = self._retriever.retrieve(req)
            result = result.model_copy(update={"evidence": tuple(e for e in result.evidence if all(src.message_id != message_id for src in e.sources))})
            names = account_names(message)
            aliases = ()
            if len(names) == 1 and len(selected) == 1 and names[0].casefold() in {x.casefold() for x in (selected[0].name, *selected[0].aliases)}:
                aliases = (selected[0].name, *selected[0].aliases)
            raw = retrieve_raw(self._store, user_id, message, ts, message_id, names, aliases) if status != "ambiguous" else None
            if raw:
                raw_name, raw_items = raw
                existing = {(s.message_id, s.quote.casefold()) for e in result.evidence for s in e.sources}
                added = tuple(e for e in raw_items if not all((src.message_id, src.quote.casefold()) in existing for src in e.sources))
                if raw_items:
                    result = result.model_copy(update={"raw_name": raw_name, "status": "ok", "evidence": (*result.evidence, *added)[:30]})
                self._diagnose("raw_retrieval", name=raw_name, evidence=[e.model_dump(mode="json") for e in raw_items])
            self._last_retrieval = result
            self._diagnose("retrieval", status=result.status, evidence=[e.model_dump(mode="json") for e in result.evidence])
            builder = ContextBuilder(client, verify=lambda uid, acc, res: verify_context(self._store, uid, acc, res, query=message))
            context = builder.build(user_id=user_id, message=message, timestamp=ts, accounts=tuple(selected), stakeholder_ids=people, retrieval=result, historical=req.historical)
            fingerprint = sha256(json.dumps(context.provider_request(), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
            self._diagnose("context", decisions=[asdict(d) for d in context.diagnostics.decisions], evidence_ids=[e.evidence_id for e in result.evidence], selected_ids=[e.evidence_id for i, e in enumerate(result.evidence) if context.diagnostics.decisions[i].reason == "selected_priority"], request_sha256=fingerprint)
            response = client.generate_text(context.instructions, context.messages())
            self._store.add_message(user_id, session_id, "assistant", response.text, ts, processing_status="processed")
            success = True
            return Reply(response.text, response.input_tokens)
        finally:
            self._telemetry.record_chat(time.monotonic() - started, success)

    def end_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        self._validate(user_id, session_id, ts)
        self._store.end_session(user_id, session_id, ts)
