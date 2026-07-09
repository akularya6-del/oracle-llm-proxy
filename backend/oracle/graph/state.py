import operator
from typing import Annotated, Any, TypedDict
from uuid import UUID


class LangGraphState(TypedDict):
    """
    State schema for the ORACLE V3.0 adaptive LangGraph workflow.
    Uses operator.add for lists to allow parallel nodes to append results.
    """

    # Core Metadata
    session_id: UUID
    query: str
    domain: str
    query_subtype: str | None

    # Literature Review Pipeline
    is_academic: bool
    literature_claims: Annotated[list[dict[str, Any]], operator.add]

    # Artifact Cache
    reused_artifacts: Annotated[list[dict[str, Any]], operator.add]

    # Plan & Hypotheses
    research_plan: str
    hypotheses: dict[str, dict[str, Any]]  # id -> Hypothesis data

    # Parallel Investigation
    # Evidence gathered by the 5 agents
    evidence_gathered: Annotated[list[dict[str, Any]], operator.add]

    # Evidence Market Engine
    market_estimates: Annotated[list[dict[str, Any]], operator.add]
    disputed_hypotheses: list[str]  # IDs of hypotheses that require Stage 3 debate
    market_cleared: bool
    final_market_prices: dict[str, float]  # hypothesis_id -> consensus price

    # Claims Generation (Post-Market)
    proposed_claims: Annotated[list[dict[str, Any]], operator.add]

    # Dual Verification
    verification_results_a: Annotated[list[dict[str, Any]], operator.add]
    verification_results_b: Annotated[list[dict[str, Any]], operator.add]
    verified_claims: list[dict[str, Any]]
    council_escalations: list[dict[str, Any]]  # Claims where Verifier A & B disagreed

    # Research Council
    council_assessment: dict[str, Any]

    # Final Output
    claim_pack: str
    final_report: str

    # Meta State
    error_log: Annotated[list[str], operator.add]
    current_phase: str
