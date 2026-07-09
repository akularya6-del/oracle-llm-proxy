from datetime import datetime
from typing import Any
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from oracle.db.base import Base, TimestampMixin, UUIDMixin


class ResearchArtifact(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "research_artifacts"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("research_sessions.id"), nullable=False)

    artifact_type: Mapped[str] = mapped_column(String(30), nullable=False)
    artifact_ref_id: Mapped[UUID | None] = mapped_column(nullable=True)

    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    query_embedding: Mapped[Any | None] = mapped_column(Vector(1024), nullable=True)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)

    freshness_class: Mapped[str] = mapped_column(String(10), nullable=False)
    initial_quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    reuse_count: Mapped[int] = mapped_column(Integer, default=0)
    last_reused_at: Mapped[datetime | None] = mapped_column(nullable=True)


class ArtifactReuseLog(Base, UUIDMixin):
    __tablename__ = "artifact_reuse_log"

    artifact_id: Mapped[UUID] = mapped_column(ForeignKey("research_artifacts.id"), nullable=False)
    reusing_session_id: Mapped[UUID] = mapped_column(
        ForeignKey("research_sessions.id"), nullable=False
    )

    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    freshness_at_reuse: Mapped[float] = mapped_column(Float, nullable=False)

    reuse_type: Mapped[str] = mapped_column(String(20), nullable=False)
    quality_delta: Mapped[float | None] = mapped_column(Float, nullable=True)
    cost_saved_usd: Mapped[float] = mapped_column(Numeric(10, 6), default=0.0)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
