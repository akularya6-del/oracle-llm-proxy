"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-06-17 08:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Ensure extensions exist
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gin;")

    # 1. research_sessions
    op.create_table(
        "research_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("query_subtype", sa.String(length=100), nullable=True),
        sa.Column("query_mode", sa.String(length=20), nullable=False),
        sa.Column("complexity_score", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("session_cost_usd", sa.Numeric(precision=10, scale=6), nullable=False),
        sa.Column("report_path", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("langgraph_thread_id", sa.String(length=255), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("langgraph_thread_id"),
    )

    # 2. agent_runs
    op.create_table(
        "agent_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("agent_role", sa.String(length=50), nullable=False),
        sa.Column("agent_model", sa.String(length=100), nullable=False),
        sa.Column("node_name", sa.String(length=100), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("cost_usd", sa.Numeric(precision=10, scale=6), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("metadata_", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 3. session_costs
    op.create_table(
        "session_costs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("agent_model", sa.String(length=100), nullable=False),
        sa.Column("agent_role", sa.String(length=50), nullable=False),
        sa.Column("node_name", sa.String(length=100), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("cost_usd", sa.Numeric(precision=10, scale=6), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 4. hypotheses
    op.create_table(
        "hypotheses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("statement", sa.Text(), nullable=False),
        sa.Column("prediction", sa.Text(), nullable=False),
        sa.Column("falsification", sa.Text(), nullable=False),
        sa.Column("assigned_agents", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("alpha", sa.Float(), nullable=False),
        sa.Column("beta", sa.Float(), nullable=False),
        sa.Column("prior_confidence", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("supports", sa.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("contradicts", sa.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("qualifies", sa.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("investigation_summary", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 5. sources
    op.create_table(
        "sources",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("reliability_score", sa.Float(), nullable=False),
        sa.Column("domain_scores", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("first_cited_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("citation_count", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("url"),
    )

    # 6. claims
    op.create_table(
        "claims",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("statement", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("prev_version_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("alpha", sa.Float(), nullable=False),
        sa.Column("beta", sa.Float(), nullable=False),
        sa.Column("prior_confidence", sa.Float(), nullable=False),
        sa.Column("decay_class", sa.String(length=1), nullable=False),
        sa.Column("last_reinforced", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decay_applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("effective_uncertainty", sa.Float(), nullable=False),
        sa.Column("propagated_from", sa.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("created_by_agent", sa.String(length=100), nullable=True),
        sa.Column("debate_round", sa.Integer(), nullable=True),
        sa.Column("hypothesis_id", sa.Uuid(), nullable=True),
        sa.Column("embedding", Vector(1024), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["hypothesis_id"],
            ["hypotheses.id"],
        ),
        sa.ForeignKeyConstraint(
            ["prev_version_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        "CREATE INDEX idx_claims_embedding ON claims USING hnsw (embedding vector_cosine_ops)"
    )
    op.execute(
        "CREATE INDEX idx_claims_statement_fts "
        "ON claims USING gin(to_tsvector('english', statement))"
    )

    # 7. claim_versions
    op.create_table(
        "claim_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("statement", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("changed_by_agent", sa.String(length=100), nullable=False),
        sa.Column("change_reason", sa.Text(), nullable=True),
        sa.Column("alpha_snapshot", sa.Float(), nullable=False),
        sa.Column("beta_snapshot", sa.Float(), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 8. evidence
    op.create_table(
        "evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("stance", sa.String(length=20), nullable=False),
        sa.Column("strength", sa.Float(), nullable=False),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.Column("retrieved_by_agent", sa.String(length=100), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["sources.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 9. claim_belief_history
    op.create_table(
        "claim_belief_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("alpha_before", sa.Float(), nullable=False),
        sa.Column("beta_before", sa.Float(), nullable=False),
        sa.Column("alpha_after", sa.Float(), nullable=False),
        sa.Column("beta_after", sa.Float(), nullable=False),
        sa.Column("update_type", sa.String(length=50), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["evidence.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 10. claim_relationships
    op.create_table(
        "claim_relationships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_claim_id", sa.Uuid(), nullable=False),
        sa.Column("target_claim_id", sa.Uuid(), nullable=False),
        sa.Column("relationship", sa.String(length=30), nullable=False),
        sa.Column("strength", sa.Float(), nullable=False),
        sa.Column("established_by", sa.String(length=100), nullable=False),
        sa.Column("evidence_ids", sa.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_claim_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["target_claim_id"],
            ["claims.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 11. claim_dependencies
    op.create_table(
        "claim_dependencies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_claim_id", sa.Uuid(), nullable=False),
        sa.Column("target_claim_id", sa.Uuid(), nullable=False),
        sa.Column("dependency_type", sa.String(length=30), nullable=False),
        sa.Column("dependency_weight", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_claim_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["target_claim_id"],
            ["claims.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 12. entities
    op.create_table(
        "entities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("mention_count", sa.Integer(), nullable=False),
        sa.Column("embedding", Vector(1024), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        "CREATE INDEX idx_entities_embedding ON entities USING hnsw (embedding vector_cosine_ops)"
    )

    # 13. entity_mentions
    op.create_table(
        "entity_mentions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["entity_id"],
            ["entities.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 14. hypothesis_evidence
    op.create_table(
        "hypothesis_evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hypothesis_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("stance", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["evidence.id"],
        ),
        sa.ForeignKeyConstraint(
            ["hypothesis_id"],
            ["hypotheses.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 15. counterfactual_scenarios
    op.create_table(
        "counterfactual_scenarios",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("hypothesis_id", sa.Uuid(), nullable=False),
        sa.Column("false_world_description", sa.Text(), nullable=False),
        sa.Column("predicted_signals", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("signals_found", sa.ARRAY(sa.Boolean()), nullable=False),
        sa.Column("counterfactual_strength", sa.Float(), nullable=False),
        sa.Column("generated_by", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["hypothesis_id"],
            ["hypotheses.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 16. market_estimates
    op.create_table(
        "market_estimates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("hypothesis_id", sa.Uuid(), nullable=False),
        sa.Column("agent_model", sa.String(length=100), nullable=False),
        sa.Column("stage", sa.Integer(), nullable=False),
        sa.Column("estimate", sa.Float(), nullable=False),
        sa.Column("confidence_in_estimate", sa.Float(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["hypothesis_id"],
            ["hypotheses.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_market_estimates_session", "market_estimates", ["session_id", "stage"], unique=False
    )

    # 17. market_aggregations
    op.create_table(
        "market_aggregations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("hypothesis_id", sa.Uuid(), nullable=False),
        sa.Column("stage", sa.Integer(), nullable=False),
        sa.Column("market_price", sa.Float(), nullable=False),
        sa.Column("std_dev", sa.Float(), nullable=False),
        sa.Column("n_agents", sa.Integer(), nullable=False),
        sa.Column("min_estimate", sa.Float(), nullable=False),
        sa.Column("max_estimate", sa.Float(), nullable=False),
        sa.Column("disagreement_level", sa.String(length=20), nullable=False),
        sa.Column("agent_weights", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("raw_estimates", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["hypothesis_id"],
            ["hypotheses.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 18. papers
    op.create_table(
        "papers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("doi", sa.String(length=500), nullable=True),
        sa.Column("arxiv_id", sa.String(length=100), nullable=True),
        sa.Column("semantic_scholar_id", sa.String(length=100), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("authors", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("abstract", sa.Text(), nullable=True),
        sa.Column("full_text_path", sa.Text(), nullable=True),
        sa.Column("citation_count", sa.Integer(), nullable=False),
        sa.Column("is_open_access", sa.Boolean(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("embedding", Vector(1024), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("arxiv_id"),
        sa.UniqueConstraint("doi"),
        sa.UniqueConstraint("semantic_scholar_id"),
    )
    op.execute(
        "CREATE INDEX idx_papers_embedding ON papers USING hnsw (embedding vector_cosine_ops)"
    )

    # 19. paper_citations
    op.create_table(
        "paper_citations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("citing_paper_id", sa.Uuid(), nullable=False),
        sa.Column("cited_paper_id", sa.Uuid(), nullable=False),
        sa.Column("context_excerpt", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["cited_paper_id"],
            ["papers.id"],
        ),
        sa.ForeignKeyConstraint(
            ["citing_paper_id"],
            ["papers.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("citing_paper_id", "cited_paper_id", name="uq_paper_citation"),
    )

    # 20. paper_claims
    op.create_table(
        "paper_claims",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paper_id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=True),
        sa.Column("claim_text", sa.Text(), nullable=False),
        sa.Column("evidence_type", sa.String(length=50), nullable=False),
        sa.Column("methodology_note", sa.Text(), nullable=True),
        sa.Column("sample_size", sa.Integer(), nullable=True),
        sa.Column("extracted_by", sa.String(length=100), nullable=False),
        sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["paper_id"],
            ["papers.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 21. research_artifacts
    op.create_table(
        "research_artifacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("artifact_type", sa.String(length=30), nullable=False),
        sa.Column("artifact_ref_id", sa.Uuid(), nullable=True),
        sa.Column("query_text", sa.Text(), nullable=False),
        sa.Column("query_embedding", Vector(1024), nullable=True),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("freshness_class", sa.String(length=10), nullable=False),
        sa.Column("initial_quality_score", sa.Float(), nullable=True),
        sa.Column("reuse_count", sa.Integer(), nullable=False),
        sa.Column("last_reused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        "CREATE INDEX idx_artifacts_embedding "
        "ON research_artifacts USING hnsw (query_embedding vector_cosine_ops)"
    )

    # 22. artifact_reuse_log
    op.create_table(
        "artifact_reuse_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("artifact_id", sa.Uuid(), nullable=False),
        sa.Column("reusing_session_id", sa.Uuid(), nullable=False),
        sa.Column("similarity_score", sa.Float(), nullable=False),
        sa.Column("freshness_at_reuse", sa.Float(), nullable=False),
        sa.Column("reuse_type", sa.String(length=20), nullable=False),
        sa.Column("quality_delta", sa.Float(), nullable=True),
        sa.Column("cost_saved_usd", sa.Numeric(precision=10, scale=6), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["artifact_id"],
            ["research_artifacts.id"],
        ),
        sa.ForeignKeyConstraint(
            ["reusing_session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 23. source_reliability_scores
    op.create_table(
        "source_reliability_scores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("reliability_score", sa.Float(), nullable=False),
        sa.Column("total_citations", sa.Integer(), nullable=False),
        sa.Column("verified_citations", sa.Integer(), nullable=False),
        sa.Column("refuted_citations", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["sources.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_id", "domain", name="uq_source_reliability"),
    )

    # 24. agent_domain_performance
    op.create_table(
        "agent_domain_performance",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("agent_model", sa.String(length=100), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("query_subtype", sa.String(length=100), nullable=True),
        sa.Column("avg_quality_score", sa.Float(), nullable=False),
        sa.Column("avg_claim_precision", sa.Float(), nullable=False),
        sa.Column("avg_evidence_quality", sa.Float(), nullable=False),
        sa.Column("avg_contradiction_catch", sa.Float(), nullable=False),
        sa.Column("total_sessions", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # 25. prompt_performance
    op.create_table(
        "prompt_performance",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("prompt_template_id", sa.String(length=100), nullable=False),
        sa.Column("agent_model", sa.String(length=100), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("prompt_template", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("avg_output_quality", sa.Float(), nullable=False),
        sa.Column("avg_verified_rate", sa.Float(), nullable=False),
        sa.Column("avg_diversity_score", sa.Float(), nullable=False),
        sa.Column("total_uses", sa.Integer(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # 26. debate_structure_outcomes
    op.create_table(
        "debate_structure_outcomes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("structure_fingerprint", sa.String(length=200), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("round_sequence", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("total_rounds_run", sa.Integer(), nullable=False),
        sa.Column("final_quality_score", sa.Float(), nullable=False),
        sa.Column("cost_usd", sa.Numeric(precision=10, scale=6), nullable=False),
        sa.Column("time_seconds", sa.Integer(), nullable=False),
        sa.Column("total_uses", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # 27. verification_method_effectiveness
    op.create_table(
        "verification_method_effectiveness",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("method_name", sa.String(length=100), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("errors_caught", sa.Integer(), nullable=False),
        sa.Column("errors_missed", sa.Integer(), nullable=False),
        sa.Column("false_positives", sa.Integer(), nullable=False),
        sa.Column("avg_precision", sa.Float(), nullable=False),
        sa.Column("total_applications", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # 28. hypothesis_structure_outcomes
    op.create_table(
        "hypothesis_structure_outcomes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("hypothesis_count", sa.Integer(), nullable=False),
        sa.Column("hypotheses_verified", sa.Integer(), nullable=False),
        sa.Column("hypotheses_refuted", sa.Integer(), nullable=False),
        sa.Column("hypotheses_open", sa.Integer(), nullable=False),
        sa.Column("final_quality_score", sa.Float(), nullable=False),
        sa.Column("market_diversity_score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 29. council_effectiveness_log
    op.create_table(
        "council_effectiveness_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("minority_positions_surfaced", sa.Integer(), nullable=False),
        sa.Column("minority_used_in_report", sa.Boolean(), nullable=False),
        sa.Column("coherence_issues_found", sa.Integer(), nullable=False),
        sa.Column("completeness_gaps_found", sa.Integer(), nullable=False),
        sa.Column("completeness_score", sa.Float(), nullable=True),
        sa.Column("estimated_quality_delta", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 30. verification_runs
    op.create_table(
        "verification_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("pipeline", sa.String(length=10), nullable=False),
        sa.Column("agent_model", sa.String(length=100), nullable=False),
        sa.Column("verdict", sa.String(length=20), nullable=False),
        sa.Column("confidence_adjustment", sa.Float(), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("chain_of_thought", sa.Text(), nullable=True),
        sa.Column("specific_objection", sa.Text(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 31. verification_discordances
    op.create_table(
        "verification_discordances",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("path_a_verdict", sa.String(length=20), nullable=False),
        sa.Column("path_b_verdict", sa.String(length=20), nullable=False),
        sa.Column("path_a_reason", sa.Text(), nullable=True),
        sa.Column("path_b_reason", sa.Text(), nullable=True),
        sa.Column("resolution", sa.String(length=20), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 32. council_assessments
    op.create_table(
        "council_assessments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("steelman_findings", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("coherence_issues", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("completeness_gaps", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("completeness_score", sa.Float(), nullable=True),
        sa.Column("overall_research_quality", sa.Float(), nullable=True),
        sa.Column("council_summary", sa.Text(), nullable=True),
        sa.Column("council_a_model", sa.String(length=100), nullable=False),
        sa.Column("council_b_model", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["research_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 33. minority_position_outcomes
    op.create_table(
        "minority_position_outcomes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("council_assessment_id", sa.Uuid(), nullable=False),
        sa.Column("hypothesis_id", sa.Uuid(), nullable=True),
        sa.Column("minority_confidence", sa.Float(), nullable=False),
        sa.Column("market_consensus", sa.Float(), nullable=False),
        sa.Column("steelman_argument", sa.Text(), nullable=False),
        sa.Column("recommendation", sa.String(length=30), nullable=False),
        sa.Column("used_in_final_report", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["council_assessment_id"],
            ["council_assessments.id"],
        ),
        sa.ForeignKeyConstraint(
            ["hypothesis_id"],
            ["hypotheses.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 34. agent_calibration_scores
    op.create_table(
        "agent_calibration_scores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("agent_model", sa.String(length=100), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("calibration_score", sa.Float(), nullable=False),
        sa.Column("sessions_used", sa.Integer(), nullable=False),
        sa.Column("estimated_values", sa.ARRAY(sa.Float()), nullable=False),
        sa.Column("actual_values", sa.ARRAY(sa.Float()), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("agent_model", "domain", name="uq_calibration_agent_domain"),
    )

    # 35. agent_bandit_states
    op.create_table(
        "agent_bandit_states",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("agent_model", sa.String(length=100), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("query_subtype", sa.String(length=100), nullable=True),
        sa.Column("alpha", sa.Float(), nullable=False),
        sa.Column("beta", sa.Float(), nullable=False),
        sa.Column("sessions_used", sa.Integer(), nullable=False),
        sa.Column("quality_threshold", sa.Float(), nullable=False),
        sa.Column("last_sampled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "agent_model", "domain", "query_subtype", name="uq_bandit_agent_domain_subtype"
        ),
    )


def downgrade() -> None:
    # Drop tables in reverse order of creation
    op.drop_table("agent_bandit_states")
    op.drop_table("agent_calibration_scores")
    op.drop_table("minority_position_outcomes")
    op.drop_table("council_assessments")
    op.drop_table("verification_discordances")
    op.drop_table("verification_runs")
    op.drop_table("council_effectiveness_log")
    op.drop_table("hypothesis_structure_outcomes")
    op.drop_table("verification_method_effectiveness")
    op.drop_table("debate_structure_outcomes")
    op.drop_table("prompt_performance")
    op.drop_table("agent_domain_performance")
    op.drop_table("source_reliability_scores")
    op.drop_table("artifact_reuse_log")
    op.drop_index("idx_artifacts_embedding", table_name="research_artifacts")
    op.drop_table("research_artifacts")
    op.drop_table("paper_claims")
    op.drop_table("paper_citations")
    op.drop_index("idx_papers_embedding", table_name="papers")
    op.drop_table("papers")
    op.drop_table("market_aggregations")
    op.drop_index("idx_market_estimates_session", table_name="market_estimates")
    op.drop_table("market_estimates")
    op.drop_table("counterfactual_scenarios")
    op.drop_table("hypothesis_evidence")
    op.drop_table("entity_mentions")
    op.drop_index("idx_entities_embedding", table_name="entities")
    op.drop_table("entities")
    op.drop_table("claim_dependencies")
    op.drop_table("claim_relationships")
    op.drop_table("claim_belief_history")
    op.drop_table("evidence")
    op.drop_table("claim_versions")
    op.drop_index("idx_claims_statement_fts", table_name="claims")
    op.drop_index("idx_claims_embedding", table_name="claims")
    op.drop_table("claims")
    op.drop_table("sources")
    op.drop_table("hypotheses")
    op.drop_table("session_costs")
    op.drop_table("agent_runs")
    op.drop_table("research_sessions")
