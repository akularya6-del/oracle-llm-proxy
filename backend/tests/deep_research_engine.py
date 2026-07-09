import asyncio

from tests.live_debate_test import MODELS, BedrockClient, C, banner, step

# We'll map the roles to specific models from the 9-model lineup
ROLES = {
    "director": MODELS["director"], # Deepseek
    "advocate": MODELS["seat1"],    # Nemotron
    "skeptic": MODELS["seat2"],     # Kimi
    "risk_analyst": MODELS["seat3"], # Ministral
    "domain_expert": MODELS["seat4"],# Qwen
}

class DeepResearchEngine:
    """
    Implements the 5-Round Deep Research & Debate methodology.
    """
    def __init__(self, query: str, rounds: int = 5):
        self.query = query
        self.client = BedrockClient()
        self.rounds = rounds
        self.knowledge_base = ""
        self.debate_history = ""
        self.followup_history = ""
        self.round_findings = []  # Stores data per round for the final handoff

    async def _research_phase(self, round_num: int, target_queries: str = "") -> str:
        """Phase A or Phase C (Follow-up) - Conducts internal deep research."""
        system = (
            "You are a rigorous Research Agent. Your goal is to gather Facts, Evidence, "
            "Counterarguments, Expert opinions, and Unknowns. You must document everything "
            "discovered without summarizing prematurely."
        )
        if target_queries:
            user = f"ROUND {round_num} FOLLOW-UP RESEARCH\n\nOriginal Topic: {self.query}\n\nCurrent Knowledge:\n{self.knowledge_base}\n\nTarget Areas to Investigate Based on Debate:\n{target_queries}\n\nConduct a second research pass to verify claims, resolve contradictions, and close knowledge gaps. Output 500-800 words."
        else:
            user = f"ROUND {round_num} INITIAL RESEARCH\n\nTopic: {self.query}\n\nCurrent Knowledge Base:\n{self.knowledge_base if self.knowledge_base else 'None (Round 1)'}\n\nConduct deep research on the topic. Gather Facts, Evidence, Supporting data, Counterarguments, Expert opinions, Technical findings, Risks, Assumptions, Unknowns, Edge cases. Document everything discovered. Output 500-800 words."

        response = await self.client.chat("director", system, user, temperature=0.5, max_tokens=1500)
        return response

    async def _debate_seat(self, role: str, label: str, round_num: int) -> str:
        """Individual expert attacks the current knowledge base."""
        system = (
            f"You are the {label} in a rigorous internal debate. "
            "Do NOT seek agreement. Seek weaknesses. Challenge assumptions, attack weak conclusions, "
            "identify missing evidence, expose logical flaws, highlight risks, and propose alternative explanations."
        )
        user = f"ROUND {round_num} DEBATE\n\nTopic: {self.query}\n\nCurrent Knowledge Base (from research):\n{self.knowledge_base}\n\nIdentify weaknesses, logical flaws, missing evidence, and alternative explanations from the perspective of a {label}. Output ~300 words."

        # We pass the role directly if it exists in MODELS, otherwise map it
        model_key_map = {
            "advocate": "seat1",
            "skeptic": "seat2",
            "risk_analyst": "seat3",
            "domain_expert": "seat4"
        }

        response = await self.client.chat(model_key_map[role], system, user, temperature=0.7, max_tokens=600)
        return f"[{label}]\n{response}\n"

    async def _debate_phase(self, round_num: int) -> str:
        """Phase B - 4-way parallel debate."""
        seats = [
            ("advocate", "Advocate Position"),
            ("skeptic", "Skeptic Position"),
            ("risk_analyst", "Risk Analyst Position"),
            ("domain_expert", "Domain Expert Position"),
        ]
        tasks = [self._debate_seat(role, label, round_num) for role, label in seats]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        debate_transcript = ""
        for (role, label), result in zip(seats, results):
            if isinstance(result, Exception):
                debate_transcript += f"[{label}] Failed to generate response.\n"
            else:
                debate_transcript += result + "\n"
        return debate_transcript

    async def _extract_weaknesses(self, debate_transcript: str) -> str:
        """Extracts unresolved questions from the debate for Phase C."""
        system = "You are an analytical extractor. Identify the exact questions, disputed claims, and missing evidence from the debate transcript."
        user = f"Extract a bulleted list of uncertainties, unanswered questions, and disputed claims from this debate:\n\n{debate_transcript}\n\nRespond ONLY with the list."
        response = await self.client.chat("director", system, user, temperature=0.3, max_tokens=500)
        return response

    async def run_round(self, round_num: int):
        banner(f"ROUND {round_num} / {self.rounds}", C.MAGENTA)

        # Phase A: Research
        step("Phase A:", "Research", C.CYAN)
        research = await self._research_phase(round_num)
        self.knowledge_base += f"\n\n--- Round {round_num} Research ---\n{research}"

        # Phase B: Debate
        step("Phase B:", "Debate (Advocate, Skeptic, Risk, Domain)", C.YELLOW)
        debate = await self._debate_phase(round_num)
        self.debate_history += f"\n\n--- Round {round_num} Debate ---\n{debate}"

        # Phase C: Follow-up
        step("Phase C:", "Extracting weaknesses & Follow-up Research", C.BLUE)
        weaknesses = await self._extract_weaknesses(debate)
        followup = await self._research_phase(round_num, target_queries=weaknesses)
        self.knowledge_base += f"\n\n--- Round {round_num} Follow-up Research ---\n{followup}"

        # Store for handoff package
        self.round_findings.append({
            "round": round_num,
            "research": research,
            "debate": debate,
            "follow_up": followup
        })

    async def generate_handoff_package(self) -> dict:
        """Final Phase - Synthesize all rounds into the Handoff Package JSON."""
        banner("FINAL PHASE — Generating Handoff Package", C.GREEN)
        system = (
            "You are an executive synthesizer. Your task is to produce a structured, exhaustive knowledge package "
            "optimized for a separate AI system to generate the final report. Do NOT write the final report yourself. "
            "Produce ONLY valid JSON. No markdown fences. Ensure maximum accuracy, scrutiny, and evidence quality."
        )

        user = f"""Based on the following 5 rounds of research and debate, generate the Handoff Package.

Topic: {self.query}

Complete Knowledge Base:
{self.knowledge_base}

Complete Debate History:
{self.debate_history}

Output ONLY valid JSON matching this schema:
{{
  "executive_summary": "High-level findings",
  "evidence_repository": ["Evidence 1", "Evidence 2..."],
  "contradictions_found": ["Contradiction 1", "Contradiction 2..."],
  "risks_and_uncertainties": ["Risk 1", "Uncertainty 1..."],
  "assumptions": ["Assumption 1", "Assumption 2..."],
  "confidence_assessment": [
    {{
      "conclusion": "Major Conclusion 1",
      "confidence_score": 85,
      "supporting_evidence": "...",
      "counter_evidence": "...",
      "remaining_unknowns": "..."
    }}
  ]
}}"""
        raw = await self.client.chat("director", system, user, temperature=0.3, max_tokens=3000, json_mode=True)
        try:
            return BedrockClient._robust_parse_json(raw)
        except Exception as e:
            return {"error": f"Failed to parse Handoff Package: {str(e)}", "raw": raw}

    async def execute(self):
        """Run the full 5-round engine."""
        for r in range(1, self.rounds + 1):
            await self.run_round(r)

        handoff_data = await self.generate_handoff_package()

        # Attach the final object
        self.handoff_package = handoff_data
        self.handoff_package["round_findings"] = self.round_findings
        return self
