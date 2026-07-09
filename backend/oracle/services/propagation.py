import math
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.models.claims import Claim, ClaimDependency
from oracle.services.bayesian import bayesian_engine


class UncertaintyPropagationService:
    """
    Phase 8: Uncertainty Propagation.
    Calculates Bayesian uncertainty across the Claim Graph when
    derived claims depend on foundational claims.
    """

    @staticmethod
    async def propagate(db: AsyncSession, target_claim_id: UUID) -> None:
        """
        Recursively update the effective uncertainty of a claim
        based on the uncertainty of its dependencies.
        """
        # Fetch the target claim
        stmt = select(Claim).where(Claim.id == target_claim_id)
        result = await db.execute(stmt)
        target_claim = result.scalar_one_or_none()

        if not target_claim:
            return

        # Fetch dependencies where target_claim is derived from others
        dep_stmt = select(ClaimDependency).where(ClaimDependency.source_claim_id == target_claim_id)
        dep_result = await db.execute(dep_stmt)
        dependencies = list(dep_result.scalars().all())

        if not dependencies:
            # Base uncertainty = local uncertainty
            target_claim.effective_uncertainty = bayesian_engine.calculate_uncertainty(
                target_claim.alpha, target_claim.beta
            )
            await db.commit()
            return

        # Calculate joint uncertainty
        # If C depends on A and B, Var(C) is approximately local_var + sum(weight_i^2 * Var(i))
        local_variance = (
            bayesian_engine.calculate_uncertainty(target_claim.alpha, target_claim.beta) ** 2
        )

        propagated_variance = 0.0

        for dep in dependencies:
            # Fetch base claim
            base_stmt = select(Claim).where(Claim.id == dep.target_claim_id)
            base_result = await db.execute(base_stmt)
            base_claim = base_result.scalar_one_or_none()

            if base_claim:
                weight = dep.dependency_weight
                base_variance = base_claim.effective_uncertainty**2
                propagated_variance += (weight**2) * base_variance

        total_variance = local_variance + propagated_variance
        target_claim.effective_uncertainty = math.sqrt(total_variance)

        await db.commit()


propagation_engine = UncertaintyPropagationService()
