from langgraph.graph import END, START, StateGraph

from oracle.graph.nodes import (
    artifact_check_node,
    claim_generation_node,
    claim_pack_node,
    convergence_node,
    council_node,
    debate_node,
    intake_node,
    investigation_seat_1,
    investigation_seat_2,
    investigation_seat_3,
    investigation_seat_4,
    investigation_seat_5,
    literature_review_node,
    market_aggregation_node,
    market_estimation_node,
    planning_node,
    synthesis_node,
    verification_path_a,
    verification_path_b,
)
from oracle.graph.state import LangGraphState


def build_graph() -> StateGraph:
    """Builds the ORACLE V3.0 LangGraph architecture."""

    workflow = StateGraph(LangGraphState)

    # Phase 1: Intake
    workflow.add_node("intake", intake_node)
    workflow.add_node("artifact_check", artifact_check_node)
    workflow.add_node("literature_review", literature_review_node)

    # Phase 2: Planning
    workflow.add_node("planning", planning_node)

    # Phase 3: Investigation (Parallel)
    workflow.add_node("investigate_1", investigation_seat_1)
    workflow.add_node("investigate_2", investigation_seat_2)
    workflow.add_node("investigate_3", investigation_seat_3)
    workflow.add_node("investigate_4", investigation_seat_4)
    workflow.add_node("investigate_5", investigation_seat_5)

    # Phase 4: Market Engine
    workflow.add_node("market_estimation", market_estimation_node)
    workflow.add_node("market_aggregation", market_aggregation_node)
    workflow.add_node("focused_debate", debate_node)
    workflow.add_node("claim_generation", claim_generation_node)

    # Phase 5: Verification
    workflow.add_node("verification_a", verification_path_a)
    workflow.add_node("verification_b", verification_path_b)
    workflow.add_node("convergence", convergence_node)

    # Phase 6: Council
    workflow.add_node("council", council_node)

    # Phase 7: Synthesis
    workflow.add_node("claim_pack", claim_pack_node)
    workflow.add_node("synthesis", synthesis_node)

    # EDGE ROUTING

    workflow.add_edge(START, "intake")
    workflow.add_edge("intake", "artifact_check")

    # Conditional logic: If academic -> lit review -> planning. Else -> planning.
    def route_after_artifact(state: LangGraphState):
        if state.get("is_academic"):
            return "literature_review"
        return "planning"

    workflow.add_conditional_edges("artifact_check", route_after_artifact)
    workflow.add_edge("literature_review", "planning")

    # Parallel Fan-out for Investigation
    workflow.add_edge("planning", "investigate_1")
    workflow.add_edge("planning", "investigate_2")
    workflow.add_edge("planning", "investigate_3")
    workflow.add_edge("planning", "investigate_4")
    workflow.add_edge("planning", "investigate_5")

    # Fan-in to Market Estimation
    # In LangGraph, when multiple nodes point to a single node,
    # it waits for all of them to finish if configured as a parallel branch/fan-in.
    workflow.add_edge("investigate_1", "market_estimation")
    workflow.add_edge("investigate_2", "market_estimation")
    workflow.add_edge("investigate_3", "market_estimation")
    workflow.add_edge("investigate_4", "market_estimation")
    workflow.add_edge("investigate_5", "market_estimation")

    workflow.add_edge("market_estimation", "market_aggregation")

    # Conditional logic: If extreme disagreement -> debate -> aggregate. Else -> claims.
    def route_after_aggregation(state: LangGraphState):
        if state.get("disputed_hypotheses"):
            return "focused_debate"
        return "claim_generation"

    workflow.add_conditional_edges("market_aggregation", route_after_aggregation)
    workflow.add_edge("focused_debate", "market_aggregation")  # Loops back once

    # Fan-out to Verification
    workflow.add_edge("claim_generation", "verification_a")
    workflow.add_edge("claim_generation", "verification_b")

    # Fan-in to Convergence
    workflow.add_edge("verification_a", "convergence")
    workflow.add_edge("verification_b", "convergence")

    workflow.add_edge("convergence", "council")
    workflow.add_edge("council", "claim_pack")
    workflow.add_edge("claim_pack", "synthesis")
    workflow.add_edge("synthesis", END)

    return workflow


# Compile graph immediately so it can be imported and executed
compiled_graph = build_graph().compile()
