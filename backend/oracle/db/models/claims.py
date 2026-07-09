import math
from datetime import datetime
from typing import Any
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import ARRAY, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from oracle.db.base import Base, TimestampMixin, UUIDMixin


class Source(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "sources"

    url: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.75)
    domain_scores: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    first_cited_at: Mapped[datetime | None] = mapped_column(nullable=True)
    citation_count: Mapped[int] = mapped_column(Integer, default=0)


class Claim(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "claims"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    prev_version_id: Mapped[UUID | None] = mapped_column(ForeignKey("claims.id"), nullable=True)

    status: Mapped[str] = mapped_column(String(30), nullable=False)
    alpha: Mapped[float] = mapped_column(Float, default=5.0)
    beta: Mapped[float] = mapped_column(Float, default=5.0)
    prior_confidence: Mapped[float] = mapped_column(Float, default=0.5)

    decay_class: Mapped[str] = mapped_column(String(1), default="B")
    last_reinforced: Mapped[datetime | None] = mapped_column(nullable=True)
    decay_applied_at: Mapped[datetime | None] = mapped_column(nullable=True)

    effective_uncertainty: Mapped[float] = mapped_column(Float, default=0.2)
    propagated_from: Mapped[list[UUID]] = mapped_column(
        ARRAY(Uuid), default=list
    )

    created_by_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    debate_round: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hypothesis_id: Mapped[UUID | None] = mapped_column(ForeignKey("hypotheses.id"), nullable=True)

    embedding: Mapped[Any | None] = mapped_column(Vector(1024), nullable=True)

    @property
    def posterior_confidence(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    @property
    def uncertainty(self) -> float:
        return math.sqrt(
            (self.alpha * self.beta)
            / (((self.alpha + self.beta) ** 2) * (self.alpha + self.beta + 1))
        )


class ClaimVersion(Base, UUIDMixin):
    __tablename__ = "claim_versions"

    claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)

    changed_by_agent: Mapped[str] = mapped_column(String(100), nullable=False)
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    alpha_snapshot: Mapped[float] = mapped_column(Float, nullable=False)
    beta_snapshot: Mapped[float] = mapped_column(Float, nullable=False)

    changed_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class ClaimBeliefHistory(Base, UUIDMixin):
    __tablename__ = "claim_belief_history"

    claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)

    alpha_before: Mapped[float] = mapped_column(Float, nullable=False)
    beta_before: Mapped[float] = mapped_column(Float, nullable=False)
    alpha_after: Mapped[float] = mapped_column(Float, nullable=False)
    beta_after: Mapped[float] = mapped_column(Float, nullable=False)

    update_type: Mapped[str] = mapped_column(String(50), nullable=False)
    evidence_id: Mapped[UUID | None] = mapped_column(ForeignKey("evidence.id"), nullable=True)

    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class Evidence(Base, UUIDMixin):
    __tablename__ = "evidence"

    claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)
    source_id: Mapped[UUID] = mapped_column(ForeignKey("sources.id"), nullable=False)

    stance: Mapped[str] = mapped_column(String(20), nullable=False)
    strength: Mapped[float] = mapped_column(Float, nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)

    retrieved_by_agent: Mapped[str] = mapped_column(String(100), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class ClaimRelationship(Base, UUIDMixin):
    __tablename__ = "claim_relationships"

    source_claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)
    target_claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)

    relationship: Mapped[str] = mapped_column(String(30), nullable=False)
    strength: Mapped[float] = mapped_column(Float, default=0.5)
    established_by: Mapped[str] = mapped_column(String(100), nullable=False)
    evidence_ids: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid), default=list)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class ClaimDependency(Base, UUIDMixin):
    __tablename__ = "claim_dependencies"

    source_claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)
    target_claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)

    dependency_type: Mapped[str] = mapped_column(String(30), nullable=False)
    dependency_weight: Mapped[float] = mapped_column(Float, default=0.5)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class Entity(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "entities"

    name: Mapped[str] = mapped_column(String(500), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.7)
    mention_count: Mapped[int] = mapped_column(Integer, default=0)
    embedding: Mapped[Any | None] = mapped_column(Vector(1024), nullable=True)


class EntityMention(Base, UUIDMixin):
    __tablename__ = "entity_mentions"

    entity_id: Mapped[UUID] = mapped_column(ForeignKey("entities.id"), nullable=False)
    claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
