import math
from collections import defaultdict
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.models.market import MarketAggregation, MarketEstimate


class EvidenceMarketService:
    """
    Evidence Market Engine (Phase 3).
    Transforms agent debate into a prediction market for epistemic rigor.
    """

    @staticmethod
    async def get_agent_calibration(db: AsyncSession, agent_model: str, domain: str) -> float:
        """
        Retrieves the historical calibration weight for an agent in a specific domain.
        Returns 1.0 if no history exists (uniform weighting).
        (In a full implementation, this queries the agent_bandit_states table.)
        """
        # Stub for Phase 3: assume equal calibration weights initially
        return 1.0

    @staticmethod
    async def record_estimates(
        db: AsyncSession,
        session_id: UUID,
        agent_model: str,
        stage: int,
        estimates: dict[UUID, dict[str, Any]],
    ) -> list[MarketEstimate]:
        """
        Record independent estimates from a single agent.
        estimates = {hypothesis_id: {"estimate": 0.75, "confidence": 0.8, "rationale": "..."}}
        """
        records = []
        for hyp_id, data in estimates.items():
            record = MarketEstimate(
                session_id=session_id,
                hypothesis_id=hyp_id,
                agent_model=agent_model,
                stage=stage,
                estimate=data["estimate"],
                confidence_in_est=data.get("confidence", 0.5),
                rationale=data.get("rationale", ""),
            )
            db.add(record)
            records.append(record)

        await db.commit()
        return records

    @staticmethod
    async def aggregate_market(
        db: AsyncSession, session_id: UUID, domain: str, stage: int
    ) -> dict[UUID, dict[str, Any]]:
        """
        Calculate the calibration-weighted market price and standard deviation
        for all hypotheses in the current session.
        """
        stmt = select(MarketEstimate).where(
            MarketEstimate.session_id == session_id, MarketEstimate.stage == stage
        )
        result = await db.execute(stmt)
        all_estimates = result.scalars().all()

        # Group by hypothesis
        grouped = defaultdict(list)
        for est in all_estimates:
            grouped[est.hypothesis_id].append(est)

        aggregations = {}

        for hyp_id, est_list in grouped.items():
            if not est_list:
                continue

            total_weight = 0.0
            weighted_sum = 0.0
            raw_estimates = []

            for est in est_list:
                weight = await EvidenceMarketService.get_agent_calibration(
                    db, est.agent_model, domain
                )
                total_weight += weight
                weighted_sum += est.estimate * weight
                raw_estimates.append(est.estimate)

            market_price = weighted_sum / total_weight if total_weight > 0 else 0.0

            # Calculate Standard Deviation to detect disagreement
            n = len(raw_estimates)
            if n > 1:
                variance = sum((x - market_price) ** 2 for x in raw_estimates) / (n - 1)
                std_dev = math.sqrt(variance)
            else:
                std_dev = 0.0

            # Classify disagreement
            if std_dev > 0.18 or (max(raw_estimates) - min(raw_estimates) > 0.40):
                disagreement_level = "HIGH"
            elif std_dev > 0.10:
                disagreement_level = "MEDIUM"
            else:
                disagreement_level = "LOW"

            # Record the aggregation
            agg = MarketAggregation(
                session_id=session_id,
                hypothesis_id=hyp_id,
                stage=stage,
                market_price=market_price,
                std_dev=std_dev,
                n_agents=n,
                disagreement_level=disagreement_level,
            )
            db.add(agg)

            aggregations[hyp_id] = {
                "market_price": market_price,
                "std_dev": std_dev,
                "disagreement_level": disagreement_level,
                "raw_estimates": raw_estimates,
            }

        await db.commit()
        return aggregations


market_engine = EvidenceMarketService()
