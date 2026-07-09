from datetime import datetime
from typing import Any
from uuid import UUID

import sqlalchemy
from sqlalchemy import Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from oracle.db.base import Base, TimestampMixin, UUIDMixin


class ResearchSession(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "research_sessions"

    query: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)
    query_subtype: Mapped[str | None] = mapped_column(String(100), nullable=True)
    query_mode: Mapped[str] = mapped_column(String(20), default="convergent")
    complexity_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    config: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    session_cost_usd: Mapped[float] = mapped_column(Numeric(10, 6), default=0.0)
    report_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    langgraph_thread_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    # Relationships
    agent_runs: Mapped[list["AgentRun"]] = relationship(
        "AgentRun", back_populates="session", cascade="all, delete-orphan"
    )


class AgentRun(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "agent_runs"

    session_id: Mapped[UUID] = mapped_column(
        sqlalchemy.ForeignKey("research_sessions.id"), nullable=False
    )
    agent_role: Mapped[str] = mapped_column(String(50), nullable=False)
    agent_model: Mapped[str] = mapped_column(String(100), nullable=False)
    node_name: Mapped[str] = mapped_column(String(100), nullable=False)

    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Numeric(10, 6), default=0.0)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    status: Mapped[str] = mapped_column(String(20), nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    session: Mapped["ResearchSession"] = relationship(
        "ResearchSession", back_populates="agent_runs"
    )


class SessionCost(Base, UUIDMixin):
    __tablename__ = "session_costs"

    session_id: Mapped[UUID] = mapped_column(
        sqlalchemy.ForeignKey("research_sessions.id"), nullable=False
    )
    agent_model: Mapped[str] = mapped_column(String(100), nullable=False)
    agent_role: Mapped[str] = mapped_column(String(50), nullable=False)
    node_name: Mapped[str] = mapped_column(String(100), nullable=False)

    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_usd: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        default=datetime.utcnow, server_default=sqlalchemy.func.now()
    )
