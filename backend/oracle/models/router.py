import random

from oracle.models.base import BaseLanguageModel
from oracle.models.bedrock import BedrockModel
from oracle.models.registry import registry

# In a pure Bedrock deployment, Seat 5 candidate models are cheaper/faster alternative
# models available on Bedrock to provide diverse secondary opinions.
CANDIDATE_MODELS = [
    "anthropic.claude-3-haiku-20240307-v1:0",
    "meta.llama3-8b-instruct-v1:0",
    "mistral.mistral-small-2402-v1:0",
    "cohere.command-light-text-v14",
]


def get_dynamic_seat5_model(domain: str, query_subtype: str | None = None) -> BaseLanguageModel:
    """
    Implements Thompson Sampling to select the best available Bedrock model
    for Seat 5 based on the research domain.

    (Stubbed for Phase 1. In Phase 7, this will query the agent_bandit_states table
    to sample from Beta distributions per model.)
    """
    # Fallback/Phase 1 logic: Random selection to ensure diversity
    selected_model_id = random.choice(CANDIDATE_MODELS)

    # We dynamically instantiate a BedrockModel and return it
    keys = registry.settings.models

    # Approximate generic pricing for small models
    return BedrockModel(
        api_key=keys.BEDROCK_API_KEY,
        base_url=keys.BEDROCK_PROXY_URL,
        model_id=selected_model_id,
        pricing_input=0.15,
        pricing_output=0.60,
    )
