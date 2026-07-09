import math
from datetime import UTC, datetime


class BayesianClaimService:
    """
    Core engine for the Bayesian Claim Graph (Phase 2).
    Manages probability distributions for claims based on evidence and decay.
    """

    # Base prior for any new claim with no market or empirical history
    PRIOR_ALPHA = 5.0
    PRIOR_BETA = 5.0

    @staticmethod
    def calculate_posterior(alpha: float, beta: float) -> float:
        """Calculate the expected value of the Beta distribution (confidence)."""
        return alpha / (alpha + beta)

    @staticmethod
    def calculate_uncertainty(alpha: float, beta: float) -> float:
        """Calculate the variance/uncertainty of the Beta distribution."""
        variance = (alpha * beta) / (((alpha + beta) ** 2) * (alpha + beta + 1))
        return math.sqrt(variance)

    @staticmethod
    def update_with_evidence(
        alpha: float, beta: float, evidence_strength: float, stance: str
    ) -> tuple[float, float]:
        """
        Update a claim's distribution based on new evidence.
        evidence_strength should be [0.0, 1.0] indicating reliability/weight.
        """
        # Weight factor controls how much 1 piece of evidence moves the distribution
        k = 2.0 * evidence_strength

        new_alpha = alpha
        new_beta = beta

        if stance == "SUPPORTS":
            new_alpha += k
        elif stance == "REFUTES":
            new_beta += k

        return new_alpha, new_beta

    @staticmethod
    def apply_temporal_decay(
        alpha: float,
        beta: float,
        last_reinforced: datetime,
        decay_class: str,
        current_time: datetime | None = None,
    ) -> tuple[float, float]:
        """
        Decay confidence toward the uniform prior over time.
        Different claim types decay at different rates.
        """
        if current_time is None:
            current_time = datetime.now(UTC)

        days_elapsed = (current_time - last_reinforced).days
        if days_elapsed <= 0:
            return alpha, beta

        # Half-lives in days
        half_lives = {
            "A": 30,  # Fast-moving tech news, social signals
            "B": 180,  # Market trends, startup metrics
            "C": 730,  # Academic consensus, proven scientific claims
            "D": 3650,  # Fundamental principles, math theorems
        }

        half_life = half_lives.get(decay_class, 180)

        # Exponential decay factor lambda
        decay_factor = math.exp(-math.log(2) * days_elapsed / half_life)

        # Decay alpha and beta towards the prior (5.0, 5.0)
        new_alpha = (
            BayesianClaimService.PRIOR_ALPHA
            + (alpha - BayesianClaimService.PRIOR_ALPHA) * decay_factor
        )
        new_beta = (
            BayesianClaimService.PRIOR_BETA
            + (beta - BayesianClaimService.PRIOR_BETA) * decay_factor
        )

        return new_alpha, new_beta


bayesian_engine = BayesianClaimService()
