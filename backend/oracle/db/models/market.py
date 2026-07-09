from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ARRAY, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from oracle.db.base import Base, UUIDMixin


class MarketEstimate(Base, UUIDMixin):
    __tablename__ = "market_estimates"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)
    hypothesis_id: Mapped[UUID] = mapped_column(ForeignKey("hypotheses.id"), nullable=False)

    agent_model: Mapped[str] = mapped_column(String(100), nullable=False)
    stage: Mapped[int] = mapped_column(Integer, nullable=False)  # 1 or 2

    estimate: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_in_estimate: Mapped[float] = mapped_column(Float, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)

    submitted_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class MarketAggregation(Base, UUIDMixin):
    __tablename__ = "market_aggregations"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)
    hypothesis_id: Mapped[UUID] = mapped_column(ForeignKey("hypotheses.id"), nullable=False)

    stage: Mapped[int] = mapped_column(Integer, nullable=False)

    market_price: Mapped[float] = mapped_column(Float, nullable=False)
    std_dev: Mapped[float] = mapped_column(Float, nullable=False)
    n_agents: Mapped[int] = mapped_column(Integer, nullable=False)

    min_estimate: Mapped[float] = mapped_column(Float, nullable=False)
    max_estimate: Mapped[float] = mapped_column(Float, nullable=False)

    disagreement_level: Mapped[str] = mapped_column(String(20), nullable=False)

    agent_weights: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    raw_estimates: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    computed_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class AgentCalibrationScore(Base, UUIDMixin):
    __tablename__ = "agent_calibration_scores"

    agent_model: Mapped[str] = mapped_column(String(100), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)

    calibration_score: Mapped[float] = mapped_column(Float, default=0.5)
    sessions_used: Mapped[int] = mapped_column(Integer, default=0)

    estimated_values: Mapped[list[float]] = mapped_column(ARRAY(Float), default=list)
    actual_values: Mapped[list[float]] = mapped_column(ARRAY(Float), default=list)

    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("agent_model", "domain", name="uq_calibration_agent_domain"),
    )


class AgentBanditState(Base, UUIDMixin):
    __tablename__ = "agent_bandit_states"

    agent_model: Mapped[str] = mapped_column(String(100), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)
    query_subtype: Mapped[str | None] = mapped_column(String(100), nullable=True)

    alpha: Mapped[float] = mapped_column(Float, default=1.0)
    beta: Mapped[float] = mapped_column(Float, default=1.0)
    sessions_used: Mapped[int] = mapped_column(Integer, default=0)
    quality_threshold: Mapped[float] = mapped_column(Float, default=0.75)

    last_sampled_at: Mapped[datetime | None] = mapped_column(nullable=True)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint(
            "agent_model", "domain", "query_subtype", name="uq_bandit_agent_domain_subtype"
        ),
    )
