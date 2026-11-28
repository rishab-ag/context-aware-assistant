"""Validated, non-persistent representations of identities and memory candidates."""
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Stakeholder(StrictModel):
    stakeholder_id: str
    name: str
    aliases: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()


class Account(StrictModel):
    user_id: str
    account_id: str
    name: str
    aliases: tuple[str, ...] = ()
    stakeholders: tuple[Stakeholder, ...] = ()


class ProposedMemory(StrictModel):
    """Model proposal, not an accepted or persisted fact."""
    account_reference: str | None
    memory_type: Literal["account", "stakeholder", "business_fact", "account_preference", "stakeholder_preference", "event", "commitment", "deadline", "other"]
    subject: str
    attribute: str
    value: str
    source_quote: str
    effective_at: datetime | None
    cancel_effective_at: datetime | None = None
    cardinality: Literal["single", "multi"] = "single"
    event_status: Literal["occurred", "planned", "unknown"] | None = Field(description="Event occurrence state, independent of memory retention and factual validity; null for non-events.")
    assertion_status: Literal["confirmed", "tentative", "disputed"] = Field(description="Certainty of the claim; never infer confirmation from a date.")
    scope: Literal["durable", "temporary"] = Field(description="Applicability of a task instruction or preference, not retention of dated business events.")

    @field_validator("subject", "attribute", "value", "source_quote")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Value must not be blank")
        return value


class QueryAnalysis(StrictModel):
    account_references: list[str] = Field(max_length=15)
    intent: Literal["statement", "question", "mixed", "follow_up", "draft", "recommendation", "comparison", "other"]
    topics: list[str] = Field(max_length=20)
    historical: bool
    temporary_scope: str | None


class ExtractionResponse(StrictModel):
    analysis: QueryAnalysis | None = None
    memories: list[ProposedMemory] = Field(max_length=100)


class EntityReference(StrictModel):
    status: Literal["resolved", "new", "ambiguous", "unresolved"]
    account_id: str | None
    name: str | None
    stakeholder_id: str | None
    reason: str


class MemoryCandidate(StrictModel):
    account: EntityReference
    memory_type: str
    subject: str
    attribute: str
    value: str
    source_message_id: int
    source_quote: str
    recorded_at: datetime
    effective_at: datetime | None
    cancel_effective_at: datetime | None = None
    cardinality: Literal["single", "multi"] = "single"
    event_status: Literal["occurred", "planned", "unknown"] | None
    assertion_status: Literal["confirmed", "tentative", "disputed"]
    scope: Literal["durable", "temporary"]


class Rejection(StrictModel):
    index: int
    reason: str


class ExtractionResult(StrictModel):
    analysis: QueryAnalysis | None = None
    candidates: tuple[MemoryCandidate, ...]
    rejected: tuple[Rejection, ...]
