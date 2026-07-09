from oracle.graph.state import LangGraphState
from oracle.models.registry import get_model


async def verification_path_a(state: LangGraphState) -> dict:
    """
    Verification Path A: Formal Logic Verification
    Model: Verifier A (Seat 3 equivalent, e.g., Llama 3 70B via Bedrock)
    """
    model = get_model("verifier_a")

    results = []
    for claim in state.get("proposed_claims", []):
        prompt = f"""
        EVALUATION FRAMEWORK: Formal Logical Validity

        CLAIM: {claim["statement"]}
        EVIDENCE: {claim["evidence_excerpt"]}

        Evaluate whether the evidence logically supports the claim.
        Consider:
        1. Is the inference valid?
        2. Are there unstated assumptions?

        Return JSON exactly like:
        {{"verdict": "VERIFIED" | "DISPUTED" | "REJECTED", "failure_reason": "..."}}
        """

        response = await model.generate(prompt=prompt, json_mode=True)
        # Parse JSON and append
        # (In a real system, we'd add proper JSON parsing with Pydantic here)
        import json

        try:
            parsed = json.loads(response.content)
            results.append(
                {"claim_id": claim.get("id"), "verdict": parsed.get("verdict", "DISPUTED")}
            )
        except Exception:
            results.append(
                {"claim_id": claim.get("id"), "verdict": "DISPUTED", "error": "Parse failed"}
            )

    return {"verification_results_a": results}


async def verification_path_b(state: LangGraphState) -> dict:
    """
    Verification Path B: Evidence Chain Verification
    Model: Verifier B (e.g., Claude 3.5 Sonnet via Bedrock)
    """
    model = get_model("verifier_b")

    results = []
    for claim in state.get("proposed_claims", []):
        prompt = f"""
        EVALUATION FRAMEWORK: Explicit Chain of Thought Evidence Tracing

        CLAIM: {claim["statement"]}
        EVIDENCE EXCERPT: {claim["evidence_excerpt"]}

        Trace the reasoning step by step. Does the excerpt ACTUALLY say what is claimed?
        Return JSON exactly like:
        {{"verdict": "VERIFIED" | "DISPUTED" | "REJECTED", "specific_objection": "..."}}
        """

        response = await model.generate(prompt=prompt, json_mode=True)
        import json

        try:
            parsed = json.loads(response.content)
            results.append(
                {"claim_id": claim.get("id"), "verdict": parsed.get("verdict", "DISPUTED")}
            )
        except Exception:
            results.append({"claim_id": claim.get("id"), "verdict": "DISPUTED"})

    return {"verification_results_b": results}


async def convergence_node(state: LangGraphState) -> dict:
    """
    Compares Path A and Path B.
    Sends conflicts to Council.
    """
    res_a = {r["claim_id"]: r["verdict"] for r in state.get("verification_results_a", [])}
    res_b = {r["claim_id"]: r["verdict"] for r in state.get("verification_results_b", [])}

    verified = []
    escalations = []

    for claim in state.get("proposed_claims", []):
        cid = claim.get("id")
        va = res_a.get(cid)
        vb = res_b.get(cid)

        if va == "VERIFIED" and vb == "VERIFIED":
            verified.append(claim)
        elif va == "REJECTED" or vb == "REJECTED":
            pass  # Discard
        else:
            # Conflict (Verified/Disputed, Disputed/Disputed)
            escalations.append(claim)

    return {
        "verified_claims": verified,
        "council_escalations": escalations,
        "current_phase": "verification_convergence",
    }
