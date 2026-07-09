from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.models.hypotheses import Hypothesis
from oracle.services.bayesian import bayesian_engine


class HypothesisTreeService:
    """
    Manages the Hypothesis Tree structure for Phase 2.
    Handles mutually exclusive relationships and probability propagation.
    """

    @staticmethod
    async def create_hypotheses(
        db: AsyncSession, session_id: UUID, hypotheses_data: list[dict[str, Any]]
    ) -> list[Hypothesis]:
        """
        Create a set of hypotheses for a research session.
        Expected data format: [{statement: "...", prediction: "...", falsification: "..."}]
        """
        hypotheses = []
        for data in hypotheses_data:
            h = Hypothesis(
                session_id=session_id,
                statement=data["statement"],
                prediction=data.get("prediction", ""),
                falsification=data.get("falsification", ""),
                status="GENERATING",
                alpha=bayesian_engine.PRIOR_ALPHA,
                beta=bayesian_engine.PRIOR_BETA,
                prior_confidence=bayesian_engine.calculate_posterior(
                    bayesian_engine.PRIOR_ALPHA, bayesian_engine.PRIOR_BETA
                ),
            )
            db.add(h)
            hypotheses.append(h)

        await db.commit()
        for h in hypotheses:
            await db.refresh(h)

        return hypotheses

    @staticmethod
    async def set_mutually_exclusive(
        db: AsyncSession, hypothesis_id: UUID, exclusive_ids: list[UUID]
    ):
        """Link hypotheses that cannot be simultaneously true."""
        stmt = select(Hypothesis).where(Hypothesis.id == hypothesis_id)
        result = await db.execute(stmt)
        h = result.scalar_one_or_none()

        if h:
            # We would append, but since we are stubbing lists directly in pg
            current = h.contradicts or []
            h.contradicts = list(set(current + exclusive_ids))
            await db.commit()

    @staticmethod
    async def get_active_hypotheses(db: AsyncSession, session_id: UUID) -> list[Hypothesis]:
        """Get all hypotheses currently under investigation."""
        stmt = select(Hypothesis).where(
            Hypothesis.session_id == session_id,
            Hypothesis.status.in_(["GENERATING", "INVESTIGATING", "DEBATING", "OPEN"]),
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())


hypothesis_service = HypothesisTreeService()
