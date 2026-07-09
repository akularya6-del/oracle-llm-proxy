class CostTrackingService:
    """
    Tracks and aggregates token costs across all models in a research session.
    """

    @staticmethod
    async def log_cost(
        session_id: str,
        agent_model: str,
        agent_role: str,
        node_name: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
    ):
        """Log a specific interaction cost to the database."""
        # Stub for Phase 1
        pass

    @staticmethod
    async def get_session_cost(session_id: str) -> float:
        """Get the total accumulated cost for a session."""
        return 0.0
