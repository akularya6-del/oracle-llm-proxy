from oracle.models.openai_compat import OpenAICompatibleModel


class BedrockModel(OpenAICompatibleModel):
    """
    Unified Bedrock Model implementation.
    Since the entire architecture routes through a single Bedrock proxy,
    we configure different logical seats to use different underlying Bedrock models
    to preserve epistemic diversity.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model_id: str,
        pricing_input: float,
        pricing_output: float,
    ):
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            default_model=model_id,
            pricing_input=pricing_input,
            pricing_output=pricing_output,
        )


def create_bedrock_model(role: str, api_key: str, base_url: str) -> BedrockModel:
    """
    Maps ORACLE logical roles to specific Bedrock foundation models.
    Pricing is approximate ($/1M tokens) based on public AWS pricing.
    """

    # Director & Judge: Claude 3.5 Sonnet (Strongest overall reasoning)
    if role in ["director", "judge", "seat1"]:
        return BedrockModel(
            api_key=api_key,
            base_url=base_url,
            model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
            pricing_input=3.00,
            pricing_output=15.00,
        )

    # Synthesis & Memory: Claude 3 Haiku (Fast, excellent synthesis, cost-effective)
    elif role in ["seat2", "council_b", "memory"]:
        return BedrockModel(
            api_key=api_key,
            base_url=base_url,
            model_id="anthropic.claude-3-haiku-20240307-v1:0",
            pricing_input=0.25,
            pricing_output=1.25,
        )

    # Precision Analyst & Verification: Llama 3 70B (Different architecture, strict logic)
    elif role in ["seat3", "verifier_a"]:
        return BedrockModel(
            api_key=api_key,
            base_url=base_url,
            model_id="meta.llama3-70b-instruct-v1:0",
            pricing_input=0.72,
            pricing_output=0.72,
        )

    # Literature & Council A: Cohere Command R+ (Great at grounding/document reading)
    elif role in ["seat4", "council_a"]:
        return BedrockModel(
            api_key=api_key,
            base_url=base_url,
            model_id="cohere.command-r-plus-v1:0",
            pricing_input=3.00,
            pricing_output=15.00,
        )

    # Verification Path B: Mistral Large 2 (Independent alternative logic)
    elif role == "verifier_b":
        return BedrockModel(
            api_key=api_key,
            base_url=base_url,
            model_id="mistral.mistral-large-2402-v1:0",
            pricing_input=4.00,
            pricing_output=12.00,
        )

    # Default fallback
    else:
        return BedrockModel(
            api_key=api_key,
            base_url=base_url,
            model_id="anthropic.claude-3-haiku-20240307-v1:0",
            pricing_input=0.25,
            pricing_output=1.25,
        )
