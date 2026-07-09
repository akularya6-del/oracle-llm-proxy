import math
from datetime import datetime
from uuid import UUID

from sqlalchemy import ARRAY, Boolean, Float, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from oracle.db.base import Base, TimestampMixin, UUIDMixin


class Hypothesis(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "hypotheses"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)

    statement: Mapped[str] = mapped_column(Text, nullable=False)
    prediction: Mapped[str] = mapped_column(Text, nullable=False)
    falsification: Mapped[str] = mapped_column(Text, nullable=False)

    assigned_agents: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    alpha: Mapped[float] = mapped_column(Float, default=5.0)
    beta: Mapped[float] = mapped_column(Float, default=5.0)
    prior_confidence: Mapped[float] = mapped_column(Float, default=0.5)

    status: Mapped[str] = mapped_column(String(30), nullable=False)

    supports: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid), default=list)
    contradicts: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid), default=list)
    qualifies: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid), default=list)

    investigation_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    @property
    def posterior_confidence(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    @property
    def uncertainty(self) -> float:
        return math.sqrt(
            (self.alpha * self.beta)
            / (((self.alpha + self.beta) ** 2) * (self.alpha + self.beta + 1))
        )


class HypothesisEvidence(Base, UUIDMixin):
    __tablename__ = "hypothesis_evidence"

    hypothesis_id: Mapped[UUID] = mapped_column(ForeignKey("hypotheses.id"), nullable=False)
    evidence_id: Mapped[UUID] = mapped_column(ForeignKey("evidence.id"), nullable=False)

    stance: Mapped[str] = mapped_column(String(20), nullable=False)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class CounterfactualScenario(Base, UUIDMixin):
    __tablename__ = "counterfactual_scenarios"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)
    hypothesis_id: Mapped[UUID] = mapped_column(ForeignKey("hypotheses.id"), nullable=False)

    false_world_description: Mapped[str] = mapped_column(Text, nullable=False)
    predicted_signals: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    signals_found: Mapped[list[bool]] = mapped_column(ARRAY(Boolean), default=list)
    counterfactual_strength: Mapped[float] = mapped_column(Float, default=0.5)

    generated_by: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
