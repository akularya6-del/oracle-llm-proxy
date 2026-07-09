from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    Boolean,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from oracle.db.base import Base, UUIDMixin


class SourceReliabilityScore(Base, UUIDMixin):
    __tablename__ = "source_reliability_scores"

    source_id: Mapped[UUID] = mapped_column(ForeignKey("sources.id"), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)

    reliability_score: Mapped[float] = mapped_column(Float, default=0.75)

    total_citations: Mapped[int] = mapped_column(Integer, default=0)
    verified_citations: Mapped[int] = mapped_column(Integer, default=0)
    refuted_citations: Mapped[int] = mapped_column(Integer, default=0)

    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("source_id", "domain", name="uq_source_reliability"),)


class AgentDomainPerformance(Base, UUIDMixin):
    __tablename__ = "agent_domain_performance"

    agent_model: Mapped[str] = mapped_column(String(100), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)
    query_subtype: Mapped[str | None] = mapped_column(String(100), nullable=True)

    avg_quality_score: Mapped[float] = mapped_column(Float, default=0.5)
    avg_claim_precision: Mapped[float] = mapped_column(Float, default=0.5)
    avg_evidence_quality: Mapped[float] = mapped_column(Float, default=0.5)
    avg_contradiction_catch: Mapped[float] = mapped_column(Float, default=0.5)

    total_sessions: Mapped[int] = mapped_column(Integer, default=0)

    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class PromptPerformance(Base, UUIDMixin):
    __tablename__ = "prompt_performance"

    prompt_template_id: Mapped[str] = mapped_column(String(100), nullable=False)
    agent_model: Mapped[str] = mapped_column(String(100), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)

    prompt_template: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)

    avg_output_quality: Mapped[float] = mapped_column(Float, default=0.5)
    avg_verified_rate: Mapped[float] = mapped_column(Float, default=0.5)
    avg_diversity_score: Mapped[float] = mapped_column(Float, default=0.5)

    total_uses: Mapped[int] = mapped_column(Integer, default=0)
    last_used_at: Mapped[datetime | None] = mapped_column(nullable=True)

    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class DebateStructureOutcome(Base, UUIDMixin):
    __tablename__ = "debate_structure_outcomes"

    structure_fingerprint: Mapped[str] = mapped_column(String(200), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)

    round_sequence: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    total_rounds_run: Mapped[int] = mapped_column(Integer, nullable=False)

    final_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    cost_usd: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False)
    time_seconds: Mapped[int] = mapped_column(Integer, nullable=False)

    total_uses: Mapped[int] = mapped_column(Integer, default=1)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class VerificationMethodEffectiveness(Base, UUIDMixin):
    __tablename__ = "verification_method_effectiveness"

    method_name: Mapped[str] = mapped_column(String(100), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)

    errors_caught: Mapped[int] = mapped_column(Integer, default=0)
    errors_missed: Mapped[int] = mapped_column(Integer, default=0)
    false_positives: Mapped[int] = mapped_column(Integer, default=0)

    avg_precision: Mapped[float] = mapped_column(Float, default=0.5)
    total_applications: Mapped[int] = mapped_column(Integer, default=0)

    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class HypothesisStructureOutcome(Base, UUIDMixin):
    __tablename__ = "hypothesis_structure_outcomes"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)

    hypothesis_count: Mapped[int] = mapped_column(Integer, nullable=False)
    hypotheses_verified: Mapped[int] = mapped_column(Integer, nullable=False)
    hypotheses_refuted: Mapped[int] = mapped_column(Integer, nullable=False)
    hypotheses_open: Mapped[int] = mapped_column(Integer, nullable=False)

    final_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    market_diversity_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class CouncilEffectivenessLog(Base, UUIDMixin):
    __tablename__ = "council_effectiveness_log"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)

    minority_positions_surfaced: Mapped[int] = mapped_column(Integer, default=0)
    minority_used_in_report: Mapped[bool] = mapped_column(Boolean, default=False)

    coherence_issues_found: Mapped[int] = mapped_column(Integer, default=0)
    completeness_gaps_found: Mapped[int] = mapped_column(Integer, default=0)

    completeness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    estimated_quality_delta: Mapped[float | None] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
