from oracle.graph.nodes.council import council_node
from oracle.graph.nodes.synthesis import claim_pack_node, synthesis_node
from oracle.graph.nodes.verification import verification_path_a, verification_path_b
from oracle.graph.state import LangGraphState

__all__ = [
    "artifact_check_node",
    "claim_generation_node",
    "claim_pack_node",
    "convergence_node",
    "council_node",
    "debate_node",
    "intake_node",
    "investigation_seat_1",
    "investigation_seat_2",
    "investigation_seat_3",
    "investigation_seat_4",
    "investigation_seat_5",
    "literature_review_node",
    "market_aggregation_node",
    "market_estimation_node",
    "planning_node",
    "synthesis_node",
    "verification_path_a",
    "verification_path_b",
]

# ---------------------------------------------------------
# Phase 1: Intake & Prep
# ---------------------------------------------------------


async def intake_node(state: LangGraphState) -> dict:
    """Classifies the domain, query subtype, and checks if academic."""
    return {"current_phase": "intake"}


async def artifact_check_node(state: LangGraphState) -> dict:
    """Checks the Semantic Artifact Cache for reusable prior research."""
    return {"current_phase": "artifact_check"}


async def literature_review_node(state: LangGraphState) -> dict:
    """Runs Semantic Scholar/arXiv extraction if domain is academic."""
    return {"current_phase": "literature_review"}


# ---------------------------------------------------------
# Phase 2: Hypothesis & Plan
# ---------------------------------------------------------


async def planning_node(state: LangGraphState) -> dict:
    """Director (Claude 3.5 Sonnet) generates research plan and Hypothesis Tree."""
    return {"current_phase": "planning"}


# ---------------------------------------------------------
# Phase 3: Investigation (Parallel)
# ---------------------------------------------------------


async def investigation_seat_1(state: LangGraphState) -> dict:
    """Seat 1 (Claude 3.5 Sonnet) investigates."""
    return {}


async def investigation_seat_2(state: LangGraphState) -> dict:
    """Seat 2 (Claude 3 Haiku) investigates."""
    return {}


async def investigation_seat_3(state: LangGraphState) -> dict:
    """Seat 3 (Llama 3 70B) investigates."""
    return {}


async def investigation_seat_4(state: LangGraphState) -> dict:
    """Seat 4 (Command R+) investigates."""
    return {}


async def investigation_seat_5(state: LangGraphState) -> dict:
    """Seat 5 (Thompson Sampled) investigates."""
    return {}


# ---------------------------------------------------------
# Phase 4: Evidence Market Engine
# ---------------------------------------------------------


async def market_estimation_node(state: LangGraphState) -> dict:
    """All agents submit independent probability estimates for hypotheses."""
    return {"current_phase": "market_estimation"}


async def market_aggregation_node(state: LangGraphState) -> dict:
    """Algorithmic aggregation, calibration weighting, and stddev check."""
    return {"current_phase": "market_aggregation"}


async def debate_node(state: LangGraphState) -> dict:
    """Focused debate only on high-disagreement hypotheses."""
    return {"current_phase": "focused_debate"}


async def claim_generation_node(state: LangGraphState) -> dict:
    """Generates Bayesian claims parameterized by final market prices."""
    return {"current_phase": "claim_generation"}


async def convergence_node(state: LangGraphState) -> dict:
    """Compares Path A and Path B. Sends conflicts to Council."""
    return {
        "current_phase": "verification_convergence",
        "verified_claims": [],
        "council_escalations": [],
    }

