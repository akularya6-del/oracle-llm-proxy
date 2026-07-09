from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from oracle.db.base import Base, UUIDMixin


class VerificationRun(Base, UUIDMixin):
    __tablename__ = "verification_runs"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)
    claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)

    pipeline: Mapped[str] = mapped_column(String(10), nullable=False)  # A or B
    agent_model: Mapped[str] = mapped_column(String(100), nullable=False)

    verdict: Mapped[str] = mapped_column(String(20), nullable=False)
    confidence_adjustment: Mapped[float | None] = mapped_column(Float, nullable=True)

    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    chain_of_thought: Mapped[str | None] = mapped_column(Text, nullable=True)
    specific_objection: Mapped[str | None] = mapped_column(Text, nullable=True)

    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class VerificationDiscordance(Base, UUIDMixin):
    __tablename__ = "verification_discordances"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)
    claim_id: Mapped[UUID] = mapped_column(ForeignKey("claims.id"), nullable=False)

    path_a_verdict: Mapped[str] = mapped_column(String(20), nullable=False)
    path_b_verdict: Mapped[str] = mapped_column(String(20), nullable=False)

    path_a_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    path_b_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    resolution: Mapped[str | None] = mapped_column(String(20), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class CouncilAssessment(Base, UUIDMixin):
    __tablename__ = "council_assessments"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)

    steelman_findings: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    coherence_issues: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    completeness_gaps: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)

    completeness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    overall_research_quality: Mapped[float | None] = mapped_column(Float, nullable=True)
    council_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    council_a_model: Mapped[str] = mapped_column(String(100), nullable=False)
    council_b_model: Mapped[str] = mapped_column(String(100), nullable=False)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class MinorityPositionOutcome(Base, UUIDMixin):
    __tablename__ = "minority_position_outcomes"

    council_assessment_id: Mapped[UUID] = mapped_column(
        ForeignKey("council_assessments.id"), nullable=False
    )
    hypothesis_id: Mapped[UUID | None] = mapped_column(ForeignKey("hypotheses.id"), nullable=True)

    minority_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    market_consensus: Mapped[float] = mapped_column(Float, nullable=False)

    steelman_argument: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(String(30), nullable=False)

    used_in_final_report: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
