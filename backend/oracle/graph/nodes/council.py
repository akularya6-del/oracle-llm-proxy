import json

from oracle.graph.state import LangGraphState
from oracle.models.registry import get_model


async def council_node(state: LangGraphState) -> dict:
    """
    Phase 5: Research Council
    Evaluates Coherence, Completeness, and Steelmans minority positions.
    """
    council_a = get_model("council_a")  # Steelman (e.g. Cohere Command R+ or Mistral)
    council_b = get_model("council_b")  # Coherence/Completeness (e.g. Claude 3 Haiku)

    # Extract data for council review
    market_estimates = state.get("market_estimates", [])
    verified_claims = state.get("verified_claims", [])
    query = state.get("query", "")

    # 1. Council A: Steelman Minority Positions
    prompt_a = f"""
    You are Research Council Member A (Steelman Advocate).

    Verified Claims: {json.dumps([c["statement"] for c in verified_claims])}
    Market Estimates: {json.dumps(market_estimates)}

    Identify any minority positions from the market estimates that disagree with the consensus.
    Construct the strongest possible argument (steelman) for the minority view.

    Return JSON with a minority_positions array. Each item must include:
    hypothesis, steelman_argument, recommendation.
    """
    response_a = await council_a.generate(prompt_a, json_mode=True)
    steelman_assessment = {}
    try:
        steelman_assessment = json.loads(response_a.content)
    except Exception:
        steelman_assessment = {"error": "Failed to parse"}

    # 2. Council B: Coherence & Completeness
    prompt_b = f"""
    You are Research Council Member B (Auditor).

    Original Query: {query}
    Verified Claims: {json.dumps([c["statement"] for c in verified_claims])}

    Task 1: Are there any contradictions between verified claims?
    Task 2: Does this completely answer the original query? What is missing?

    Return JSON:
    {{
        "coherence": {{"contradictions_found": 0, "tensions": []}},
        "completeness": {{"score": 0.0_to_1.0, "missing_aspects": []}}
    }}
    """
    response_b = await council_b.generate(prompt_b, json_mode=True)
    coherence_assessment = {}
    try:
        coherence_assessment = json.loads(response_b.content)
    except Exception:
        coherence_assessment = {"error": "Failed to parse"}

    return {
        "council_assessment": {"steelman": steelman_assessment, "audit": coherence_assessment},
        "current_phase": "council",
    }
