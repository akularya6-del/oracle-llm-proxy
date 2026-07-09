from datetime import datetime
from typing import Any
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import ARRAY, Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from oracle.db.base import Base, TimestampMixin, UUIDMixin


class Paper(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "papers"

    doi: Mapped[str | None] = mapped_column(String(500), unique=True, nullable=True)
    arxiv_id: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    semantic_scholar_id: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)

    title: Mapped[str] = mapped_column(Text, nullable=False)
    authors: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    abstract: Mapped[str | None] = mapped_column(Text, nullable=True)
    full_text_path: Mapped[str | None] = mapped_column(Text, nullable=True)

    citation_count: Mapped[int] = mapped_column(Integer, default=0)
    is_open_access: Mapped[bool] = mapped_column(Boolean, default=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    embedding: Mapped[Any | None] = mapped_column(Vector(1024), nullable=True)

    ingested_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class PaperCitation(Base, UUIDMixin):
    __tablename__ = "paper_citations"

    citing_paper_id: Mapped[UUID] = mapped_column(ForeignKey("papers.id"), nullable=False)
    cited_paper_id: Mapped[UUID] = mapped_column(ForeignKey("papers.id"), nullable=False)

    context_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("citing_paper_id", "cited_paper_id", name="uq_paper_citation"),
    )


class PaperClaim(Base, UUIDMixin):
    __tablename__ = "paper_claims"

    paper_id: Mapped[UUID] = mapped_column(ForeignKey("papers.id"), nullable=False)
    claim_id: Mapped[UUID | None] = mapped_column(ForeignKey("claims.id"), nullable=True)

    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(50), nullable=False)
    methodology_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    sample_size: Mapped[int | None] = mapped_column(Integer, nullable=True)

    extracted_by: Mapped[str] = mapped_column(String(100), nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
