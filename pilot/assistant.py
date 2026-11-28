"""Public assistant interface and synchronous per-turn orchestration."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import os
import time

from dotenv import load_dotenv

from pilot.context.builder import ContextBuilder
from pilot.llm.client import ConfigurationError, LLMConfig, Pricing, ResponsesClient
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
        if config is not None and not isinstance(config, dict):
            raise ConfigurationError("config must be a dictionary")
        if config is not None:
            try:
                pricing = config.get("pricing")
                if isinstance(pricing, dict):
                    pricing = Pricing(**pricing)
                self._config = LLMConfig(model=config.get("model"), api_key_env=config.get("api_key_env"),
                                         max_output_tokens=config.get("max_output_tokens", 1024),
                                         timeout_seconds=config.get("timeout_seconds", 30),
                                         max_retries=config.get("max_retries", 2),
                                         backoff_seconds=config.get("backoff_seconds", 0.5), pricing=pricing)
            except (TypeError, ValueError) as exc:
                raise ConfigurationError("Invalid assistant configuration") from exc
        else:
            self._config = None
        self._data_dir = data_dir
        self._store = MemoryStore(data_dir)
        self._memory = MemoryManager(self._store)
        self._retriever = MemoryRetriever(self._store)
        self._telemetry = Telemetry(data_dir)
        with self._store._connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS extraction_retries (user_id TEXT NOT NULL, message_id INTEGER NOT NULL, attempts INTEGER NOT NULL, PRIMARY KEY(user_id,message_id), FOREIGN KEY(user_id,message_id) REFERENCES messages(user_id,message_id))")
        self._llm = None

    def _client(self):
        if self._llm is None:
            if self._config is None:
                load_dotenv(override=False)
                values = [os.getenv(k) for k in ("PILOT_INPUT_PRICE_PER_MILLION", "PILOT_CACHED_INPUT_PRICE_PER_MILLION", "PILOT_OUTPUT_PRICE_PER_MILLION")]
                if any(values) and not all(values):
                    raise ConfigurationError("All three price rates must be configured together")
                self._config = LLMConfig(model=os.getenv("PILOT_MODEL") or os.getenv("PILOT_LIVE_MODEL"),
                                         api_key_env=os.getenv("PILOT_API_KEY_ENV") or "OPENAI_API_KEY",
                                         pricing=Pricing(*values) if all(values) else None)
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

    def _process(self, user_id, source, extractor):
        result = extractor.extract(user_id, source.message_id, self._identities_at(user_id, source.timestamp))
        self._memory.process(user_id, source.message_id, result)
        return result

    def chat(self, user_id: str, session_id: str, message: str, ts: datetime) -> Reply:
        self._validate(user_id, session_id, ts)
        if not isinstance(message, str) or not message.strip():
            raise ValueError("A non-empty message is required")
        started = time.monotonic()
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
            extractor = MemoryExtractor(self._store, client)
            # Retry at most one prior failed/pending turn, ordered by business time.
            with self._store._connection() as conn:
                row = conn.execute("SELECT m.message_id FROM messages m LEFT JOIN extraction_retries r ON r.user_id=m.user_id AND r.message_id=m.message_id WHERE m.user_id=? AND m.role='user' AND m.processing_status='pending' AND m.message_id!=? AND m.timestamp<=? AND COALESCE(r.attempts,0)<2 ORDER BY m.timestamp,m.message_id LIMIT 1", (user_id, message_id, stamp)).fetchone()
                if row:
                    conn.execute("INSERT INTO extraction_retries(user_id,message_id,attempts) VALUES(?,?,1) ON CONFLICT(user_id,message_id) DO UPDATE SET attempts=attempts+1", (user_id, row[0]))
            if row:
                self._process(user_id, self._store.get_message(user_id, row[0]), extractor)
            source = self._store.get_message(user_id, message_id)
            extraction = self._process(user_id, source, extractor)
            accounts = self._identities_at(user_id, ts)
            analysis = extraction.analysis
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
            builder = ContextBuilder(client, verify=lambda uid, acc, res: verify_context(self._store, uid, acc, res))
            context = builder.build(user_id=user_id, message=message, timestamp=ts, accounts=tuple(selected), stakeholder_ids=people, retrieval=result, historical=req.historical)
            response = client.generate_text(context.instructions, context.messages())
            self._store.add_message(user_id, session_id, "assistant", response.text, ts, processing_status="processed")
            success = True
            return Reply(response.text, response.input_tokens)
        finally:
            self._telemetry.record_chat(time.monotonic() - started, success)

    def end_session(self, user_id: str, session_id: str, ts: datetime) -> None:
        self._validate(user_id, session_id, ts)
        self._store.end_session(user_id, session_id, ts)
