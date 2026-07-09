import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.models.hypotheses import CounterfactualScenario, Hypothesis
from oracle.models.registry import get_model


class CounterfactualEngine:
    """
    Phase 9: Counterfactual Engine.
    Generates "What if this is false?" scenarios for high-confidence hypotheses
    and defines the specific signals that would prove it false.
    """

    @staticmethod
    async def generate_counterfactual(
        db: AsyncSession, session_id: UUID, hypothesis_id: UUID
    ) -> CounterfactualScenario | None:
        """
        Takes a highly confident hypothesis and generates a counterfactual world.
        """
        # 1. Fetch hypothesis
        stmt = select(Hypothesis).where(Hypothesis.id == hypothesis_id)
        result = await db.execute(stmt)
        h = result.scalar_one_or_none()

        if not h:
            return None

        # 2. Use Claude 3.5 Sonnet (Director) to generate the counterfactual
        model = get_model("director")

        prompt = f"""
        HYPOTHESIS: {h.statement}

        Assume this hypothesis is COMPLETELY FALSE.
        Describe the counterfactual world where it is false.
        Then, list 3 specific, measurable signals or pieces of evidence we would
        expect in the real world IF this counterfactual world were actually true.

        Return JSON:
        {{
            "false_world_description": "...",
            "predicted_signals": ["signal 1", "signal 2", "signal 3"]
        }}
        """

        response = await model.generate(prompt=prompt, json_mode=True)
        try:
            parsed = json.loads(response.content)

            cf = CounterfactualScenario(
                session_id=session_id,
                hypothesis_id=hypothesis_id,
                false_world_description=parsed.get("false_world_description", ""),
                predicted_signals=parsed.get("predicted_signals", []),
                generated_by="director",
            )
            db.add(cf)
            await db.commit()
            await db.refresh(cf)
            return cf

        except Exception:
            return None


counterfactual_engine = CounterfactualEngine()
