import random

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.models.market import AgentBanditState
from oracle.models.base import BaseLanguageModel
from oracle.models.bedrock import BedrockModel
from oracle.models.registry import registry

# Candidate models for Seat 5
CANDIDATE_MODELS = [
    "anthropic.claude-3-haiku-20240307-v1:0",
    "meta.llama3-8b-instruct-v1:0",
    "mistral.mistral-small-2402-v1:0",
    "cohere.command-light-text-v14",
]


class ThompsonRouterService:
    """
    Phase 7: Thompson Sampling Routing.
    Dynamically routes Seat 5 to the best candidate model based on historical
    calibration accuracy in the Evidence Market Engine.
    """

    @staticmethod
    def _sample_beta(alpha: float, beta: float) -> float:
        """Sample from a Beta distribution using the random module."""
        return random.betavariate(alpha, beta)

    @staticmethod
    async def get_dynamic_seat5_model(db: AsyncSession, domain: str) -> BaseLanguageModel:
        """Select a Bedrock model for Seat 5 using Thompson Sampling."""

        best_model_id = CANDIDATE_MODELS[0]
        max_sample = -1.0

        # In a real implementation we would fetch these from AgentBanditState in DB
        # For Phase 7 skeleton, we demonstrate the logic
        for model_id in CANDIDATE_MODELS:
            stmt = select(AgentBanditState).where(
                AgentBanditState.agent_model == model_id, AgentBanditState.domain == domain
            )
            result = await db.execute(stmt)
            state = result.scalar_one_or_none()

            # Default prior (uniform-ish)
            alpha = state.alpha if state else 2.0
            beta_val = state.beta if state else 2.0

            sample = ThompsonRouterService._sample_beta(alpha, beta_val)
            if sample > max_sample:
                max_sample = sample
                best_model_id = model_id

        keys = registry.settings.models

        return BedrockModel(
            api_key=keys.BEDROCK_API_KEY,
            base_url=keys.BEDROCK_PROXY_URL,
            model_id=best_model_id,
            pricing_input=0.15,
            pricing_output=0.60,
        )


thompson_router = ThompsonRouterService()
