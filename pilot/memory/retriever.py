"""Account-scoped, local retrieval; results are evidence, not answers."""
from __future__ import annotations

from datetime import datetime
import re
import sqlite3
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from pilot.memory.entity_resolver import _contains, _mentioned
from pilot.memory.extractor import _in_question
from pilot.memory.manager import MemoryManager
from pilot.memory.schemas import Account, Stakeholder
from pilot.memory.store import MemoryStore, _timestamp


class RetrievalRequest(BaseModel):
    """A caller-supplied analysis; the retriever makes no model calls."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    user_id: str = Field(min_length=1)
    session_id: str | None = None
    query: str = ""
    account_ids: tuple[str, ...] = ()
    stakeholder_ids: tuple[str, ...] = ()
    intent: str = ""
    topics: tuple[str, ...] = ()
    attributes: tuple[str, ...] = ()
    as_of: datetime
    historical: bool = False
    entity_status: Literal["resolved", "ambiguous", "unresolved"] = "unresolved"
    temporary_scope: str | None = None
    limit: int = Field(default=30, ge=1, le=100)
    recent_limit: int = Field(default=6, ge=0, le=30)

    @model_validator(mode="after")
    def no_duplicate_ids(self):
        if len(set(self.account_ids)) != len(self.account_ids) or len(set(self.stakeholder_ids)) != len(self.stakeholder_ids):
            raise ValueError("Duplicate entity IDs")
        if len(self.account_ids) > 30 or len(self.stakeholder_ids) > 100:
            raise ValueError("Too many entity IDs")
        if len(self.query) > 10000 or len(self.topics) > 30 or len(self.attributes) > 30:
            raise ValueError("Query exceeds retrieval bounds")
        return self


class Source(BaseModel):
    message_id: int
    quote: str
    timestamp: datetime


class Ranking(BaseModel):
    lexical_match: bool
    preference_for_intent: bool
    stakeholder_match: bool
    evidence_quality: str
    bm25: float | None


class Evidence(BaseModel):
    evidence_id: str
    account_id: str
    text: str
    sources: tuple[Source, ...]
    timestamp: datetime
    valid_from: datetime | None
    valid_to: datetime | None
    assertion_status: str
    lifecycle: str
    scope: str
    applicability: str
    retrieval_method: Literal["structured", "fts_memory", "fts_message", "recent_context"]
    ranking: Ranking
    role: str | None = None
    memory_type: str | None = None
    stakeholder_id: str | None = None
    event_status: str | None = None
    cardinality: str | None = None
    cancellation_source: Source | None = None


class RetrievalResult(BaseModel):
    user_id: str = Field(min_length=1)
    status: Literal["ok", "no_evidence", "ambiguous", "unresolved", "unknown_account", "unknown_stakeholder"]
    evidence: tuple[Evidence, ...] = ()
    raw_name: str | None = None
    note: str


_STOP = frozenset("a an and are as at be by can did do does for from give has have how in is it me my of on or our please tell that the their this to was were what when where which who why with would you your".split())
_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def _terms(request: RetrievalRequest, accounts: tuple[Account, ...]) -> tuple[str, ...]:
    query = " ".join((request.query, *request.topics, *request.attributes))
    for account in accounts:
        for name in sorted((account.name, *account.aliases), key=len, reverse=True):
            if name:
                query = re.sub(r"(?<!\w)" + re.escape(name) + r"(?!\w)", " ", query, flags=re.IGNORECASE)
    words = re.findall(r"[^\W_]+", query.casefold(), flags=re.UNICODE)
    return tuple(dict.fromkeys(w for w in words if w not in _STOP and len(w) > 1))[:30]


def _match_query(terms: tuple[str, ...]) -> str:
    # The tokenizer only accepts letters and digits, and every token is quoted.
    return " OR ".join('"' + t + '"' for t in terms)


def _passages(text: str, accounts: tuple[Account, ...], allowed: set[str], matcher=_mentioned) -> list[tuple[str, str]]:
    """Only whole sentences explicitly naming exactly one authorized account."""
    result = []
    for sentence in _SPLIT.split(text):
        sentence = sentence.strip()
        if not sentence:
            continue
        mentions = matcher(sentence, accounts)
        if len(mentions) == 1 and mentions[0].account_id in allowed:
            result.append((mentions[0].account_id, sentence))
    return result


class MemoryRetriever:
    def __init__(self, store: MemoryStore) -> None:
        self.store = store
        self.manager = MemoryManager(store)
        self._ensure_indexes()

    def _ensure_indexes(self) -> None:
        with self.store._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_memory_sources_message ON memory_sources(user_id, message_id, memory_id)")
            for name in ("message_fts", "memory_fts"):
                exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone()
                if name == "message_fts":
                    conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS message_fts USING fts5(user_id UNINDEXED, body, tokenize='porter unicode61')")
                    conn.execute("CREATE TRIGGER IF NOT EXISTS message_fts_ai AFTER INSERT ON messages WHEN new.role = 'user' BEGIN INSERT INTO message_fts(rowid,user_id,body) VALUES(new.rowid,new.user_id,new.content); END")
                    conn.execute("CREATE TRIGGER IF NOT EXISTS message_fts_ad AFTER DELETE ON messages WHEN old.role = 'user' BEGIN DELETE FROM message_fts WHERE rowid=old.rowid; END")
                    conn.execute("CREATE TRIGGER IF NOT EXISTS message_fts_au AFTER UPDATE OF content,role,user_id ON messages BEGIN DELETE FROM message_fts WHERE rowid=old.rowid; INSERT INTO message_fts(rowid,user_id,body) SELECT new.rowid,new.user_id,new.content WHERE new.role='user'; END")
                    if not exists:
                        conn.execute("INSERT INTO message_fts(rowid,user_id,body) SELECT rowid,user_id,content FROM messages WHERE role='user'")
                else:
                    conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(user_id UNINDEXED, account_id UNINDEXED, body, tokenize='porter unicode61')")
                    conn.execute("CREATE TRIGGER IF NOT EXISTS memory_fts_ai AFTER INSERT ON memories BEGIN INSERT INTO memory_fts(rowid,user_id,account_id,body) VALUES(new.rowid,new.user_id,new.account_id,new.subject || ' ' || new.attribute || ' ' || new.value); END")
                    conn.execute("CREATE TRIGGER IF NOT EXISTS memory_fts_ad AFTER DELETE ON memories BEGIN DELETE FROM memory_fts WHERE rowid=old.rowid; END")
                    conn.execute("CREATE TRIGGER IF NOT EXISTS memory_fts_au AFTER UPDATE ON memories BEGIN DELETE FROM memory_fts WHERE rowid=old.rowid; INSERT INTO memory_fts(rowid,user_id,account_id,body) VALUES(new.rowid,new.user_id,new.account_id,new.subject || ' ' || new.attribute || ' ' || new.value); END")
                    if not exists:
                        conn.execute("INSERT INTO memory_fts(rowid,user_id,account_id,body) SELECT rowid,user_id,account_id,subject || ' ' || attribute || ' ' || value FROM memories")

    def _identities(self, conn: sqlite3.Connection, user_id: str, instant: str) -> tuple[Account, ...]:
        rows = conn.execute("SELECT a.* FROM accounts a JOIN messages s ON s.user_id=a.user_id AND s.message_id=a.source_message_id WHERE a.user_id=? AND s.timestamp<=? ORDER BY a.account_id", (user_id, instant)).fetchall()
        result = []
        for row in rows:
            aid = row["account_id"]
            aliases = tuple(r[0] for r in conn.execute("SELECT a.alias FROM account_aliases a JOIN messages s ON s.user_id=a.user_id AND s.message_id=a.source_message_id WHERE a.user_id=? AND a.account_id=? AND s.timestamp<=? ORDER BY a.alias", (user_id, aid, instant)))
            people = conn.execute("SELECT p.* FROM stakeholders p JOIN messages s ON s.user_id=p.user_id AND s.message_id=p.source_message_id WHERE p.user_id=? AND p.account_id=? AND s.timestamp<=? ORDER BY p.stakeholder_id", (user_id, aid, instant)).fetchall()
            result.append(Account(user_id=user_id, account_id=aid, name=row["name"], aliases=aliases, stakeholders=tuple(Stakeholder(stakeholder_id=p["stakeholder_id"], name=p["name"]) for p in people)))
        return tuple(result)

    def retrieve(self, request: RetrievalRequest) -> RetrievalResult:
        if request.entity_status != "resolved" or not request.account_ids:
            return RetrievalResult(user_id=request.user_id, status="ambiguous" if request.entity_status == "ambiguous" else "unresolved", note="Account resolution is required")
        instant = _timestamp(request.as_of)
        with self.store._connection() as conn:
            accounts = self._identities(conn, request.user_id, instant)
            by_id = {a.account_id: a for a in accounts}
            if any(a not in by_id for a in request.account_ids):
                return RetrievalResult(user_id=request.user_id, status="unknown_account", note="An account is unknown or unavailable at the requested time")
            selected = tuple(by_id[i] for i in request.account_ids)
            allowed = set(request.account_ids)
            query_mentions = _mentioned(request.query, accounts)
            if any(a.account_id not in allowed for a in query_mentions):
                return RetrievalResult(user_id=request.user_id, status="ambiguous", note="Query names an account outside the resolved selection")
            known_people = {p.stakeholder_id for a in selected for p in a.stakeholders}
            if not set(request.stakeholder_ids).issubset(known_people):
                return RetrievalResult(user_id=request.user_id, status="unknown_stakeholder", note="Stakeholder is not available in the selected accounts")
            terms = _terms(request, selected)
            match = _match_query(terms)
            names = " ".join(p.name for a in selected for p in a.stakeholders if p.stakeholder_id in request.stakeholder_ids)
            name_terms = tuple(w for w in re.findall(r"[^\W_]+", names.casefold()) if len(w) > 1)
            search_match = _match_query(tuple(dict.fromkeys((*terms, *name_terms)))[:30])
            return self._collect(conn, request, accounts, selected, allowed, instant, match, search_match)

    def _collect(self, conn, req, accounts, selected, allowed, instant, match, search_match) -> RetrievalResult:
        # Compile account names once per retrieval rather than once per passage.
        patterns = [(re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)", re.IGNORECASE), account)
                    for account in accounts for name in (account.name, *account.aliases) if name.strip()]
        def mentioned(text, _accounts):
            spans = [(m.start(), m.end(), account) for pattern, account in patterns for m in pattern.finditer(text)]
            result = []
            for start, end, account in spans:
                if any(a <= start and b >= end and (a, b) != (start, end) for a, b, _ in spans):
                    continue
                if account not in result:
                    result.append(account)
            return result
        memory_matches = set()
        message_rows = []
        placeholders = ",".join("?" for _ in allowed)
        if search_match:
            memory_matches = {r[0] for r in conn.execute(f"SELECT m.memory_id FROM memory_fts f JOIN memories m ON m.rowid=f.rowid WHERE memory_fts MATCH ? AND m.user_id=? AND m.account_id IN ({placeholders}) AND m.recorded_at<=?", (search_match, req.user_id, *req.account_ids, instant))}
            memory_matches.update(r[0] for r in conn.execute(f"SELECT DISTINCT mem.memory_id FROM message_fts f CROSS JOIN messages msg CROSS JOIN memory_sources src CROSS JOIN memories mem WHERE message_fts MATCH ? AND msg.rowid=f.rowid AND src.user_id=msg.user_id AND src.message_id=msg.message_id AND mem.user_id=src.user_id AND mem.memory_id=src.memory_id AND mem.user_id=? AND mem.account_id IN ({placeholders}) AND mem.recorded_at<=? AND msg.timestamp<=?", (search_match,req.user_id,*req.account_ids,instant,instant)))
            message_rows = conn.execute("SELECT m.* FROM message_fts f JOIN messages m ON m.rowid=f.rowid WHERE message_fts MATCH ? AND m.user_id=? AND m.role='user' AND m.timestamp<=? ORDER BY m.message_id", (search_match, req.user_id, instant)).fetchall()
        temporary_sources = {}
        for row in conn.execute(f"SELECT s.message_id,s.quote,m.account_id FROM memory_sources s JOIN memories m ON m.user_id=s.user_id AND m.memory_id=s.memory_id JOIN messages msg ON msg.user_id=s.user_id AND msg.message_id=s.message_id WHERE m.user_id=? AND m.account_id IN ({placeholders}) AND m.scope='temporary' AND m.memory_type IN ('account_preference','stakeholder_preference') AND m.event_status IS NULL AND m.recorded_at<=? AND msg.timestamp<=?", (req.user_id,*req.account_ids,instant,instant)):
            temporary_sources.setdefault((row["account_id"],row["message_id"]), []).append(row["quote"])

        def temporary_allowed(account_id, message_id, passage):
            for quote in temporary_sources.get((account_id,message_id), ()):
                if passage.casefold().strip() in quote.casefold() or quote.casefold().strip() in passage.casefold():
                    return bool(req.temporary_scope and _contains(quote, req.temporary_scope))
            return True

        records = []  # (evidence, locally scoped ranking text)
        wants_preferences = any(word in req.intent.casefold() for word in ("draft", "proposal", "communication", "email"))
        for account in selected:
            memories = self.manager.project(conn, req.user_id, account.account_id, req.as_of, historical=req.historical)
            for m in memories:
                if any(a.account_id != account.account_id for a in mentioned(" ".join((m["subject"], m["attribute"], m["value"])), accounts)):
                    continue
                sid = m["stakeholder_id"]
                stakeholder_match = bool(sid and sid in req.stakeholder_ids)
                relevant = m["memory_id"] in memory_matches
                if not relevant and not stakeholder_match:
                    continue
                source_rows = conn.execute("SELECT s.message_id,s.quote,msg.timestamp,msg.content FROM memory_sources s JOIN messages msg ON msg.user_id=s.user_id AND msg.message_id=s.message_id WHERE s.user_id=? AND s.memory_id=? AND msg.timestamp<=? ORDER BY s.message_id", (req.user_id,m["memory_id"],instant)).fetchall()
                sources = []
                for s in source_rows:
                    if not s["quote"] or s["quote"] not in s["content"]:
                        continue
                    pieces = _passages(s["quote"], accounts, {account.account_id}, mentioned)
                    if pieces:
                        for _, fragment in pieces:
                            if _contains(fragment, m["value"]):
                                sources.append(Source(message_id=s["message_id"],quote=fragment,timestamp=datetime.fromisoformat(s["timestamp"])))
                    elif not mentioned(s["quote"], accounts) and all(a.account_id == account.account_id for a in mentioned(s["content"], accounts)):
                        sources.append(Source(message_id=s["message_id"],quote=s["quote"],timestamp=datetime.fromisoformat(s["timestamp"])))
                if not sources:
                    continue
                event_record = m["memory_type"] in ("event", "commitment", "deadline")
                if m["scope"] == "temporary" and not event_record:
                    if not req.temporary_scope or not any(_contains(s.quote, req.temporary_scope) for s in sources):
                        continue
                    applicability = "temporary_scope_match_expiry_unknown"
                elif event_record:
                    applicability = "event_record_occurrence_and_current_validity_unverified"
                else:
                    applicability = "durable"
                changed = m["changed_recorded_at"]
                lifecycle = m["lifecycle"]
                valid_to = m["valid_to"]
                pref = wants_preferences and m["scope"] == "durable" and m["memory_type"] in ("account_preference", "stakeholder_preference")
                quality = "disputed" if lifecycle == "disputed" or m["assertion_status"] == "disputed" else "model_confirmed_unverified" if m["assertion_status"] == "confirmed" else m["assertion_status"]
                text = f'{m["subject"]}: {m["attribute"]} = {m["value"]}'
                e = Evidence(evidence_id=m["memory_id"],account_id=account.account_id,text=text,sources=tuple(sources),timestamp=datetime.fromisoformat(m["recorded_at"]),valid_from=datetime.fromisoformat(m["valid_from"]) if m["valid_from"] else None,valid_to=datetime.fromisoformat(valid_to) if valid_to else None,assertion_status=m["assertion_status"],lifecycle=lifecycle,scope="event_record" if event_record else m["scope"],applicability=applicability,retrieval_method="fts_memory" if m["memory_type"] == "event" else "structured",ranking=Ranking(lexical_match=relevant,preference_for_intent=pref,stakeholder_match=stakeholder_match,evidence_quality=quality,bm25=None),memory_type=m["memory_type"],stakeholder_id=m["stakeholder_id"],event_status=m["event_status"],cardinality=m["cardinality"],cancellation_source=Source(message_id=m["cancellation_source"]["message_id"],quote=m["cancellation_source"]["quote"],timestamp=datetime.fromisoformat(m["cancellation_source"]["recorded_at"])) if m.get("cancellation_source") else None)
                records.append((e, " ".join((m["subject"],m["attribute"],m["value"],*(source.quote for source in sources)))))
        for row in message_rows:
            for aid, passage in _passages(row["content"], accounts, allowed, mentioned):
                if _in_question(passage, row["content"]) or not temporary_allowed(aid, row["message_id"], passage):
                    continue
                src = Source(message_id=row["message_id"],quote=passage,timestamp=datetime.fromisoformat(row["timestamp"]))
                e = Evidence(evidence_id=str(row["message_id"]),account_id=aid,text=passage,sources=(src,),timestamp=src.timestamp,valid_from=None,valid_to=None,assertion_status="unverified_user_statement",lifecycle="unknown",scope="unknown",applicability="historical_context_not_current",retrieval_method="fts_message",ranking=Ranking(lexical_match=True,preference_for_intent=False,stakeholder_match=False,evidence_quality="unverified_user_statement",bm25=None),role="user")
                records.append((e, passage))
        scoring_match = match or search_match
        if scoring_match and records:
            conn.execute("PRAGMA temp_store=MEMORY")
            conn.execute("CREATE VIRTUAL TABLE temp.scoped_rank USING fts5(body, tokenize='porter unicode61')")
            conn.executemany("INSERT INTO scoped_rank(rowid,body) VALUES (?,?)", [(i+1,body) for i,(_,body) in enumerate(records)])
            scored = {row["rowid"] - 1: row["score"] for row in conn.execute("SELECT rowid,bm25(scoped_rank) AS score FROM scoped_rank WHERE scoped_rank MATCH ?", (scoring_match,))}
        else:
            scored = {}
        ranked = []
        for i,(e,body) in enumerate(records):
            if i not in scored and not e.ranking.stakeholder_match:
                continue
            rank = e.ranking.model_copy(update={"bm25": scored.get(i), "lexical_match": i in scored})
            e = e.model_copy(update={"ranking": rank})
            quality = {"model_confirmed_unverified":0,"tentative":1,"disputed":2,"unverified_user_statement":3}.get(rank.evidence_quality,3)
            key = (not rank.lexical_match, not rank.preference_for_intent, not rank.stakeholder_match, quality, rank.bm25 if rank.bm25 is not None else 0.0, -e.timestamp.timestamp(), e.account_id, e.evidence_id, e.text)
            ranked.append((key,e))
        ranked.sort(key=lambda x:x[0])
        # Exact overlap with an already returned memory source is redundant; preserve its provenance.
        output = []
        seen = set()
        memory_quotes = {(e.account_id,s.message_id,s.quote.casefold().strip()) for _,e in ranked if e.retrieval_method in ("structured", "fts_memory") for s in e.sources}
        for _,e in ranked:
            key = (e.account_id,e.evidence_id,e.text.casefold().strip(),e.retrieval_method)
            if key in seen or (e.retrieval_method == "fts_message" and (e.account_id,int(e.evidence_id),e.text.casefold().strip()) in memory_quotes):
                continue
            seen.add(key); output.append(e)
        if req.session_id and req.recent_limit:
            rows = conn.execute("SELECT * FROM messages WHERE user_id=? AND session_id=? AND timestamp<=? ORDER BY timestamp DESC,message_id DESC LIMIT ?", (req.user_id,req.session_id,instant,req.recent_limit)).fetchall()
            for row in reversed(rows):
                for aid, passage in _passages(row["content"],accounts,allowed,mentioned):
                    if not temporary_allowed(aid, row["message_id"], passage):
                        continue
                    key = (aid,str(row["message_id"]),passage.casefold().strip(),"fts_message")
                    if key in seen or (aid,row["message_id"],passage.casefold().strip()) in memory_quotes:
                        continue
                    seen.add(key)
                    timestamp = datetime.fromisoformat(row["timestamp"])
                    output.append(Evidence(evidence_id=str(row["message_id"]),account_id=aid,text=passage,sources=(Source(message_id=row["message_id"],quote=passage,timestamp=timestamp),),timestamp=timestamp,valid_from=None,valid_to=None,assertion_status="conversation_only",lifecycle="unknown",scope="unknown",applicability="context_only",retrieval_method="recent_context",ranking=Ranking(lexical_match=False,preference_for_intent=False,stakeholder_match=False,evidence_quality="context_only",bm25=None),role=row["role"]))
        result = tuple(output[:req.limit])
        matched = any(e.retrieval_method != "recent_context" for e in result)
        return RetrievalResult(user_id=req.user_id, status="ok" if matched else "no_evidence", evidence=result, note="Evidence is not proof of an answer" if matched else "No matching scoped evidence; any recent messages are context only")
