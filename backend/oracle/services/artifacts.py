from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.models.artifacts import ResearchArtifact
from oracle.services.embeddings import embedding_service


class ArtifactCacheService:
    """
    Semantic Artifact Cache Service (Phase 2).
    Allows reusing previous research outputs instead of re-running agents.
    """

    @staticmethod
    async def find_reusable_artifacts(
        db: AsyncSession,
        query: str,
        domain: str,
        similarity_threshold: float = 0.85,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Find relevant previous research artifacts using pgvector.
        Returns a list of artifacts whose embedding is highly similar to the query.
        """

        # 1. Embed the incoming query
        query_embedding = await embedding_service.embed_text(query)

        # 2. Vector search in DB
        # Uses pgvector's cosine distance `<=>` operator
        # Cosine similarity = 1 - cosine_distance
        cosine_distance = ResearchArtifact.query_embedding.cosine_distance(query_embedding)

        stmt = (
            select(ResearchArtifact, (1.0 - cosine_distance).label("similarity"))
            .where(ResearchArtifact.domain == domain)
            .where((1.0 - cosine_distance) >= similarity_threshold)
            .order_by(cosine_distance)
            .limit(limit)
        )

        result = await db.execute(stmt)
        rows = result.all()

        # 3. Format and return
        artifacts = []
        for artifact, similarity in rows:
            artifacts.append(
                {
                    "id": str(artifact.id),
                    "query_text": artifact.query_text,
                    "artifact_type": artifact.artifact_type,
                    "similarity": float(similarity),
                    "created_at": artifact.created_at.isoformat(),
                }
            )

        return artifacts

    @staticmethod
    async def cache_artifact(
        db: AsyncSession,
        session_id: str,
        query_text: str,
        domain: str,
        artifact_type: str = "SYNTHESIS",
    ) -> ResearchArtifact:
        """Store a new piece of research in the cache for future reuse."""

        # Generate embedding
        query_embedding = await embedding_service.embed_text(query_text)

        artifact = ResearchArtifact(
            session_id=session_id,
            query_text=query_text,
            artifact_type=artifact_type,
            domain=domain,
            query_embedding=query_embedding,
            freshness_class="MEDIUM",
        )

        db.add(artifact)
        await db.commit()
        await db.refresh(artifact)

        return artifact


artifact_cache = ArtifactCacheService()
