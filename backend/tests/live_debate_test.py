"""
ORACLE V3.0 — Live 5-Round Debate Test (Direct Bedrock / boto3 Converse)
========================================================================
Runs the full Evidence Market Engine + 5-round debate pipeline.
Calls AWS Bedrock DIRECTLY via the unified boto3 `converse` API.

Active super-models on this account (Maximum Epistemic Diversity Mode):
  - deepseek.v3.2                           → Director
  - nvidia.nemotron-super-3-120b            → Seat 1
  - moonshot.kimi-k2-thinking               → Seat 2
  - mistral.ministral-3-8b-instruct         → Seat 3
  - qwen.qwen3-next-80b-a3b                 → Seat 4
  - zai.glm-5                               → Verifier A
  - mistral.mistral-large-3-675b-instruct   → Verifier B
  - minimax.minimax-m2.5                    → Council
  - qwen.qwen3-coder-next                   → Judge

Usage:
  cd backend
  uv run python tests/live_debate_test.py
"""

import asyncio
import os
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from statistics import mean, stdev

# ─────────────────────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────────────────────
from dotenv import load_dotenv

load_dotenv()

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

if not AWS_ACCESS_KEY_ID or not AWS_SECRET_ACCESS_KEY:
    # Allow running tests without credentials; real debates will fail at API call time
    import warnings

    warnings.warn(
        "AWS_ACCESS_KEY_ID and/or AWS_SECRET_ACCESS_KEY not set — Bedrock calls will fail",
        RuntimeWarning,
        stacklevel=1,
    )

# The ultimate heavyweight lineup across 9 architectures
DEEPSEEK_V3 = "deepseek.v3.2"
NEMOTRON = "nvidia.nemotron-super-3-120b"
KIMI_THINK = "moonshot.kimi-k2-thinking"
MINISTRAL_8B = "mistral.ministral-3-8b-instruct"
QWEN_80B = "qwen.qwen3-next-80b-a3b"
GLM_5 = "zai.glm-5"
MISTRAL_675B = "mistral.mistral-large-3-675b-instruct"
MINIMAX = "minimax.minimax-m2.5"
QWEN_CODER = "qwen.qwen3-coder-next"

# Role → model mapping
MODELS = {
    "director": DEEPSEEK_V3,  # Hypothesis generation
    "seat1": NEMOTRON,  # Quantitative Reasoner
    "seat2": KIMI_THINK,  # Synthesis Engine
    "seat3": MINISTRAL_8B,  # Precision Analyst
    "seat4": QWEN_80B,  # Literature / broad context agent
    "verifier_a": GLM_5,  # Formal logic verification
    "verifier_b": MISTRAL_675B,  # Evidence chain verification
    "council": MINIMAX,  # Council coherence audit
    "judge": QWEN_CODER,  # Final synthesis
}

# Evidence market constants
DISAGREEMENT_STDDEV_THRESHOLD = 0.18  # Flag HIGH disagreement
EXTREME_RANGE_THRESHOLD = 0.40  # Force debate
MAX_DEBATE_ROUNDS = 5  # ← 5 rounds as requested
BAYESIAN_K = 10  # Prior strength: α = price × k

# ─────────────────────────────────────────────────────────────
# COLOUR OUTPUT
# ─────────────────────────────────────────────────────────────


class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    MAGENTA = "\033[95m"
    BLUE = "\033[94m"
    DIM = "\033[2m"


def banner(title: str, colour: str = C.CYAN) -> None:
    """Prints a section banner."""
    width = 70
    print(f"\n{colour}{C.BOLD}{'═' * width}")
    print(f"  {title}")
    print(f"{'═' * width}{C.RESET}")


def step(label: str, value: str = "", colour: str = C.GREEN) -> None:
    """Prints a single labelled step."""
    print(f"  {colour}{C.BOLD}{label}{C.RESET} {value}")


def dim(text: str) -> None:
    """Prints dimmed text."""
    print(f"{C.DIM}  {text}{C.RESET}")


# ─────────────────────────────────────────────────────────────
# DATA STRUCTURES
# ─────────────────────────────────────────────────────────────


@dataclass
class Hypothesis:
    """A single research hypothesis under investigation."""

    id: str
    statement: str
    prediction: str


@dataclass
class MarketEstimate:
    """One agent's probability estimate for a hypothesis."""

    agent_role: str
    model: str
    hypothesis_id: str
    estimate: float
    confidence: float
    rationale: str


@dataclass
class AgentFinding:
    """Investigation findings from one research seat."""

    agent_role: str
    model: str
    evidence_points: list[str]
    raw_text: str


@dataclass
class Claim:
    """A Bayesian claim derived from market prices."""

    statement: str
    alpha: float
    beta: float
    posterior: float
    uncertainty: float
    market_price: float
    verified_a: str = "PENDING"
    verified_b: str = "PENDING"
    final_status: str = "PENDING"


# ─────────────────────────────────────────────────────────────
# BEDROCK CLIENT (minimal, no DB)
# ─────────────────────────────────────────────────────────────


class BedrockClient:
    """Direct boto3 client — uses unified converse API."""

    # Per-model approximate pricing ($/1M tokens)
    PRICING = {
        DEEPSEEK_V3: (0.14, 0.28),
        NEMOTRON: (0.40, 1.20),
        KIMI_THINK: (1.00, 3.00),
        MINISTRAL_8B: (0.10, 0.30),
        QWEN_80B: (0.30, 0.90),
        GLM_5: (0.60, 1.80),
        MISTRAL_675B: (4.00, 12.00),
        MINIMAX: (0.50, 1.50),
        QWEN_CODER: (0.30, 0.90),
    }

    def __init__(self) -> None:
        import boto3

        self.boto_client = boto3.client(
            "bedrock-runtime",
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            config=boto3.session.Config(
                read_timeout=120,  # Ministral sometimes hangs 300s+
                connect_timeout=10,
                retries={"max_attempts": 1},
            ),
        )
        self.total_cost_usd = 0.0
        self.call_log: list[dict] = []

    async def chat(
        self,
        role: str,
        system: str,
        user: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> str:
        """Call Bedrock directly via boto3 converse API."""
        model = MODELS[role]

        # Thinking models (Kimi) use internal reasoning tokens that eat the
        # output budget BEFORE the actual answer is written.  Give them extra
        # room so the JSON response isn’t squeezed out.
        THINKING_MODELS = {KIMI_THINK}
        if model in THINKING_MODELS and json_mode:
            max_tokens = max(max_tokens * 2, 4096)

        # Converse API normalizes all prompt formats
        messages = [{"role": "user", "content": [{"text": user}]}]
        system_list = [{"text": system}] if system else []

        if json_mode:
            # Not all models support tools/JSON format, so prompt engineering is safer
            messages[0]["content"][0]["text"] += (
                "\n\nRespond ONLY with valid JSON, no markdown formatting."
            )

        t0 = time.time()
        loop = asyncio.get_event_loop()

        try:
            response = await loop.run_in_executor(
                None,
                lambda: self.boto_client.converse(
                    modelId=model,
                    messages=messages,
                    system=system_list,
                    inferenceConfig={
                        "maxTokens": max_tokens,
                        "temperature": temperature,
                    },
                ),
            )
            elapsed = time.time() - t0

            # ── Robust content extraction: handles thinking models (Kimi etc.)
            # Collect ALL blocks; for json_mode, prefer ONLY text blocks
            # (skip reasoningContent) so thinking tokens don’t bleed into JSON.
            content_blocks = response["output"]["message"]["content"]
            text_parts = []
            reasoning_parts = []
            for block in content_blocks:
                if isinstance(block, dict):
                    if "text" in block:
                        text_parts.append(block["text"])
                    elif "reasoningContent" in block:
                        rc = block["reasoningContent"]
                        if isinstance(rc, dict) and "text" in rc:
                            reasoning_parts.append(rc["text"])

            if json_mode:
                # For JSON responses: use only text blocks so thinking content
                # doesn’t corrupt the JSON.  Fall back to reasoning if text empty.
                content = "\n".join(text_parts) if text_parts else "\n".join(reasoning_parts)
            else:
                # For free-text responses: join everything for richest context
                content = "\n".join(text_parts + reasoning_parts)

            content = content.strip() or "{}"

            in_tok = response["usage"]["inputTokens"]
            out_tok = response["usage"]["outputTokens"]

        except Exception as e:
            print(f"{C.RED}  [!] API Error ({model}): {e}{C.RESET}")
            content, in_tok, out_tok = "{}", 0, 0
            elapsed = time.time() - t0

        pin, pout = self.PRICING.get(model, (1.0, 3.0))
        cost = (in_tok / 1_000_000 * pin) + (out_tok / 1_000_000 * pout)
        self.total_cost_usd += cost
        self.call_log.append(
            {
                "role": role,
                "model": model,
                "in_tokens": in_tok,
                "out_tokens": out_tok,
                "cost_usd": cost,
                "elapsed_s": round(elapsed, 2),
            }
        )

        dim(
            f"[{role} / {model.split('.')[-1][:22]}] "
            f"{in_tok}+{out_tok} tok | ${cost:.5f} | {elapsed:.1f}s"
        )
        return content

    @staticmethod
    def _strip_json_fences(raw: str) -> str:
        """Strip markdown code fences that some models wrap around JSON output."""
        import re

        cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned.strip())
        return cleaned.strip()

    @staticmethod
    def _robust_parse_json(raw: str) -> dict:
        """
        Multi-stage JSON parser that survives malformed output from small models.
        Stage 1: strip code fences, direct parse.
        Stage 2: extract first {...} or [...] with regex, direct parse.
        Stage 3: line-by-line key extraction to build synthetic estimates dict.
        """
        import json as _json
        import re

        # Stage 1: strip fences and try
        cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned.strip()).strip()
        try:
            return _json.loads(cleaned)
        except Exception:
            pass

        # Stage 2: grab largest {...} block and try
        braces = re.search(r"(\{[\s\S]*\})", cleaned)
        if braces:
            try:
                return _json.loads(braces.group(1))
            except Exception:
                pass

        # Stage 3: regex-extract individual estimate lines regardless of JSON validity
        # Looks for:  "H1": 0.xx or  hypothesis_id: H1 ... estimate: 0.xx patterns
        estimates = []
        for m in re.finditer(
            r'"?hypothesis_id"?\s*:\s*"?(H\d+)"?[^}]*?"?estimate"?\s*:\s*(0\.\d+|1\.0)',
            cleaned,
            re.IGNORECASE,
        ):
            hid, est = m.group(1), float(m.group(2))
            rat_m = re.search(r'"rationale"\s*:\s*"([^"]{0,200})', cleaned[m.start() :])
            rationale = rat_m.group(1) if rat_m else ""
            estimates.append(
                {"hypothesis_id": hid, "estimate": est, "confidence": 0.7, "rationale": rationale}
            )

        if estimates:
            return {"estimates": estimates}

        # All stages failed — return empty so caller uses uniform fallback
        return {}


# ─────────────────────────────────────────────────────────────
# ORACLE DEBATE ENGINE
# ─────────────────────────────────────────────────────────────


class OracleDebateEngine:
    """
    Runs the full ORACLE evidence market + 5-round debate pipeline.
    Phase 1 → Director (DeepSeek V3) generates hypotheses
    Phase 2 → 4 seats investigate in parallel
    Phase 3 → Evidence market: Stage 1 independent estimates
    Phase 4 → Market aggregation + disagreement detection
    Phase 5 → Focused debate: max 5 rounds, HIGH-disagreement hypotheses only
    Phase 6 → Bayesian claims from final market prices
    Phase 7 → Dual verification: Path A (GLM 5) + Path B (Mistral 675B)
    Phase 8 → Council coherence + steelman audit (MiniMax M2.5)
    Phase 9 → Judge synthesis (Qwen Coder)
    """

    def __init__(self, query: str) -> None:
        self.query = query
        self.session_id = str(uuid.uuid4())[:8]
        self.client = BedrockClient()
        self.hypotheses: list[Hypothesis] = []
        self.findings: dict[str, AgentFinding] = {}
        self.stage1_estimates: list[MarketEstimate] = []
        self.market_prices: dict[str, float] = {}
        self.claims: list[Claim] = []
        self.debate_log: list[str] = []
        self.council_output: str = ""
        self.final_report: str = ""
        self.start_time = time.time()

    # ──────────────── PHASE 1: DIRECTOR ────────────────

    async def phase1_generate_hypotheses(self) -> None:
        """Director generates 3 competing hypotheses."""
        banner("PHASE 1 — Director: Hypothesis Generation", C.CYAN)
        step("Model:", MODELS["director"])
        step("Query:", self.query)

        system = (
            "You are the Director of ORACLE, a rigorous research AI. "
            "You generate a structured research plan with exactly 3 competing hypotheses. "
            "Each hypothesis must be falsifiable and mutually exclusive enough to create genuine debate. "
            "Respond ONLY with valid JSON."
        )
        user = f"""Research query: "{self.query}"

Generate exactly 3 competing hypotheses. Return JSON:
{{
  "hypotheses": [
    {{
      "id": "H1",
      "statement": "...",
      "prediction": "What we should observe if this is true"
    }},
    {{
      "id": "H2",
      "statement": "...",
      "prediction": "..."
    }},
    {{
      "id": "H3",
      "statement": "...",
      "prediction": "..."
    }}
  ],
  "research_focus": "Key tension the research must resolve"
}}"""
        raw = await self.client.chat("director", system, user, temperature=0.4, json_mode=True)

        try:
            data = BedrockClient._robust_parse_json(raw)
            for h in data["hypotheses"]:
                self.hypotheses.append(
                    Hypothesis(
                        id=h["id"],
                        statement=h["statement"],
                        prediction=h["prediction"],
                    )
                )
            focus = data.get("research_focus", "")
        except Exception as e:
            raise RuntimeError(
                f"Phase 1 JSON parse error: {e}\nRaw (first 300 chars): {raw[:300]}"
            ) from e

        print(f"\n  {C.MAGENTA}{C.BOLD}Research Focus:{C.RESET} {focus}")
        for h in self.hypotheses:
            print(f"\n  {C.BLUE}{C.BOLD}[{h.id}]{C.RESET} {h.statement}")
            print(f"  {C.DIM}Prediction: {h.prediction}{C.RESET}")

    # ──────────────── PHASE 2: INVESTIGATION ────────────────

    async def _investigate_seat(self, role: str, seat_label: str) -> AgentFinding:
        """One seat investigates all hypotheses from its unique angle."""
        hyp_text = "\n".join([f"  {h.id}: {h.statement}" for h in self.hypotheses])
        system = (
            f"You are Research {seat_label} in ORACLE. "
            "You analyze evidence for and against research hypotheses with rigorous reasoning. "
            "Be specific, cite logical evidence chains, and be willing to disagree with conventional views."
        )
        user = f"""Research query: "{self.query}"

Hypotheses under investigation:
{hyp_text}

Analyze all three hypotheses from your perspective. For each hypothesis, provide:
1. Key supporting evidence
2. Key counterevidence or limitations
3. Your analytical assessment

Be concrete and evidence-based. 600-900 words."""

        raw = await self.client.chat(role, system, user, temperature=0.7, max_tokens=1200)
        # Bug 4 fix: only retry when content is truly empty (<20 chars meaningful text).
        # Kimi's thinking tokens fill the reasoning block; the joined text is real content
        # even if it starts with chain-of-thought. Don't retry on non-empty responses.
        if not raw or len(raw.strip()) < 20:
            user_simple = (
                f'Research query: "{self.query}"\n\n'
                f"Hypotheses:\n{hyp_text}\n\n"
                "Write 400 words analyzing the evidence for each hypothesis."
            )
            raw = await self.client.chat(
                role, system, user_simple, temperature=0.5, max_tokens=1200
            )
        lines = [l.strip() for l in raw.split("\n") if l.strip()]
        return AgentFinding(
            agent_role=role,
            model=MODELS[role],
            evidence_points=lines[:8],
            raw_text=raw
            if len(raw.strip()) > 20
            else f"[{role} produced no findings — using empty placeholder]",
        )

    async def phase2_investigate(self) -> None:
        """All 4 seats investigate in parallel."""
        banner("PHASE 2 — Parallel Investigation (4 Seats)", C.CYAN)

        seats = [
            ("seat1", "Seat 1 (Nemotron 120B — Quantitative Reasoner)"),
            ("seat2", "Seat 2 (Kimi-K2 — Synthesis Engine)"),
            ("seat3", "Seat 3 (Ministral 8B — Precision Analyst)"),
            ("seat4", "Seat 4 (Qwen3 80B — Literature Agent)"),
        ]

        tasks = [self._investigate_seat(role, label) for role, label in seats]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for (role, label), result in zip(seats, results):
            if isinstance(result, Exception):
                print(f"  {C.RED}⚠ {label} failed: {result}{C.RESET}")
                # Create a placeholder finding so the agent still participates
                self.findings[role] = AgentFinding(
                    agent_role=role,
                    model=MODELS[role],
                    evidence_points=[f"[{label} encountered an error — using neutral priors]"],
                    raw_text=f"[{label} error — no findings available]",
                )
            else:
                self.findings[role] = result
                step(f"✅ {label}", "— complete")

    # ──────────────── PHASE 3: MARKET STAGE 1 ────────────────

    async def _market_estimate_seat(
        self, role: str, finding: AgentFinding, peer_context: str = ""
    ) -> list[MarketEstimate]:
        """One agent submits probability estimates with full peer context visible."""
        hyp_text = "\n".join([f"  {h.id}: {h.statement}" for h in self.hypotheses])

        system = (
            "You are participating in an Evidence Market. "
            "Submit probability estimates for each hypothesis. Probabilities MUST sum to 1.0. "
            "You CAN see all other agents' findings — use them to inform your estimate. "
            "Respond ONLY with valid JSON (no markdown, no code fences)."
        )

        peer_section = (
            f"\n\nAll agents' research findings (for full context):\n{peer_context}"
            if peer_context
            else ""
        )

        user = f"""Your own investigation findings:
{finding.raw_text[:1200]}{peer_section}

Hypotheses:
{hyp_text}

Submit probability estimates. Probabilities MUST sum to 1.0.
Each estimate needs a 2-sentence rationale explaining your reasoning.

Return ONLY valid JSON with no code fences:
{{"estimates": [
  {{"hypothesis_id": "H1", "estimate": 0.XX, "confidence": 0.XX, "rationale": "..."}},
  {{"hypothesis_id": "H2", "estimate": 0.XX, "confidence": 0.XX, "rationale": "..."}},
  {{"hypothesis_id": "H3", "estimate": 0.XX, "confidence": 0.XX, "rationale": "..."}}
]}}"""

        raw = await self.client.chat(role, system, user, temperature=0.3, json_mode=True)
        data = BedrockClient._robust_parse_json(raw)
        try:
            estimates = data.get("estimates", data.get("Estimates", []))
            if not estimates:
                raise ValueError("No 'estimates' key found")
            total = sum(e["estimate"] for e in estimates) or 1.0
            result = []
            for e in estimates:
                result.append(
                    MarketEstimate(
                        agent_role=role,
                        model=MODELS[role],
                        hypothesis_id=e["hypothesis_id"],
                        estimate=round(e["estimate"] / total, 4),
                        confidence=e.get("confidence", 0.7),
                        rationale=e.get("rationale", ""),
                    )
                )
            return result
        except Exception as ex:
            print(
                f"  {C.RED}⚠ {role} market estimate parse error: {ex} | raw[:120]: {raw[:120]}{C.RESET}"
            )
            # Uniform fallback — model still participates
            uniform = round(1.0 / len(self.hypotheses), 4)
            return [
                MarketEstimate(role, MODELS[role], h.id, uniform, 0.5, "Fallback uniform")
                for h in self.hypotheses
            ]

    async def phase3_market_stage1(self) -> None:
        """Stage 1: All agents estimate with full shared peer context."""
        banner("PHASE 3 — Evidence Market: Stage 1 (Shared-Context Estimation)", C.CYAN)
        print(f"  {C.DIM}Agents have full visibility of all peers' findings{C.RESET}\n")

        # Build shared peer context: every agent sees every other agent's findings
        all_findings_text = ""
        for r, f in self.findings.items():
            excerpt = f.raw_text[:600].strip()
            all_findings_text += f"[{r} — {MODELS[r].split('.')[-1]}]:\n{excerpt}\n\n"

        tasks = [
            self._market_estimate_seat(role, finding, peer_context=all_findings_text)
            for role, finding in self.findings.items()
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for result in results:
            if isinstance(result, list):
                self.stage1_estimates.extend(result)

        # Print estimates table
        print(f"\n  {'Agent':<12} ", end="")
        for h in self.hypotheses:
            print(f"  {h.id:^8}", end="")
        print()
        print(f"  {'─' * 12}─{'─' * 8 * len(self.hypotheses)}")
        for role in self.findings:
            print(f"  {role:<12} ", end="")
            for h in self.hypotheses:
                est = next(
                    (
                        e.estimate
                        for e in self.stage1_estimates
                        if e.agent_role == role and e.hypothesis_id == h.id
                    ),
                    0,
                )
                print(f"  {est:^8.3f}", end="")
            print()

    # ──────────────── PHASE 4: MARKET AGGREGATION ────────────────

    def phase4_aggregate_market(self) -> tuple[dict[str, dict], list[str]]:
        """Algorithmic aggregation — no LLM. Returns per-hypothesis stats."""
        banner("PHASE 4 — Market Aggregation & Disagreement Detection", C.CYAN)

        stats: dict[str, dict] = {}
        flagged: list[str] = []

        for h in self.hypotheses:
            vals = [e.estimate for e in self.stage1_estimates if e.hypothesis_id == h.id]
            if not vals:
                continue
            market_price = mean(vals)
            sd = stdev(vals) if len(vals) > 1 else 0.0
            price_range = max(vals) - min(vals)

            if price_range > EXTREME_RANGE_THRESHOLD:
                level = "EXTREME"
            elif sd > DISAGREEMENT_STDDEV_THRESHOLD:
                level = "HIGH"
            elif sd > 0.10:
                level = "MEDIUM"
            else:
                level = "LOW"

            if level in ("HIGH", "EXTREME"):
                flagged.append(h.id)

            stats[h.id] = {
                "market_price": round(market_price, 4),
                "std_dev": round(sd, 4),
                "min": round(min(vals), 4),
                "max": round(max(vals), 4),
                "disagreement": level,
                "estimates": vals,
            }
            self.market_prices[h.id] = market_price

            colour = C.RED if level == "EXTREME" else (C.YELLOW if level == "HIGH" else C.GREEN)
            print(
                f"\n  {C.BOLD}[{h.id}]{C.RESET} Market Price: {C.BOLD}{market_price:.3f}{C.RESET}"
            )
            print(f"    σ = {sd:.3f} | Range = [{min(vals):.3f} – {max(vals):.3f}]")
            print(f"    Disagreement: {colour}{C.BOLD}{level}{C.RESET}")

        if flagged:
            print(f"\n  {C.YELLOW}{C.BOLD}⚡ Flagged for debate: {', '.join(flagged)}{C.RESET}")
        else:
            print(f"\n  {C.GREEN}✅ No extreme disagreement — skipping debate{C.RESET}")

        return stats, flagged

    # ──────────────── PHASE 5: FOCUSED DEBATE ────────────────

    async def _debate_round(
        self, round_num: int, flagged_ids: list[str], current_prices: dict, previous_history: str
    ) -> str:
        """Run one round of focused debate on high-disagreement hypotheses only."""
        flagged_hyps = [h for h in self.hypotheses if h.id in flagged_ids]
        hyp_text = "\n".join([f"  {h.id}: {h.statement}" for h in flagged_hyps])

        price_text = ""
        for hid in flagged_ids:
            st = current_prices.get(hid, {})
            estimates_by_agent = {
                e.agent_role: e.estimate for e in self.stage1_estimates if e.hypothesis_id == hid
            }
            price_text += (
                f"\n  {hid}: market={st.get('market_price', 0):.3f}, "
                f"σ={st.get('std_dev', 0):.3f}, "
                f"estimates={estimates_by_agent}"
            )

        findings_summary = ""
        for role, finding in self.findings.items():
            excerpt = " ".join(finding.evidence_points[:3])[:400]
            findings_summary += f"\n  [{role}]: {excerpt}\n"

        system = (
            "You are the Debate Moderator in ORACLE's Evidence Market. "
            "Focus ONLY on hypotheses with extreme disagreement. "
            "Each agent must present NEW evidence — not just restate their position. "
            "Agents with outlier estimates must justify with specific facts."
        )
        user = f"""DEBATE ROUND {round_num} of {MAX_DEBATE_ROUNDS}

Research query: "{self.query}"

Disputed hypotheses (only these):
{hyp_text}

Market prices & agent estimates:{price_text}

Agent findings summary:{findings_summary}

Previous Debate History:
{previous_history if previous_history else "No previous rounds yet."}

Task: Identify the strongest conflicting evidence for each disputed hypothesis.
If previous rounds exist, address the rebuttals made previously and introduce NEW data.
Then, as moderator, synthesize what this round of debate reveals.
Which side has stronger evidence? What specific evidence is decisive?
Output 400-600 words."""

        response = await self.client.chat("director", system, user, temperature=0.5, max_tokens=800)
        return response

    async def phase5_focused_debate(self, stats: dict, flagged_ids: list[str]) -> None:
        """Run up to MAX_DEBATE_ROUNDS rounds on disputed hypotheses."""
        if not flagged_ids:
            banner("PHASE 5 — Focused Debate", C.CYAN)
            print(f"  {C.GREEN}✅ Market consensus achieved — debate skipped{C.RESET}")
            return

        banner(f"PHASE 5 — Focused Debate ({MAX_DEBATE_ROUNDS} rounds max)", C.CYAN)
        print(f"  {C.YELLOW}Hypotheses requiring resolution: {', '.join(flagged_ids)}{C.RESET}\n")

        cumulative_transcript = ""

        for rnd in range(1, MAX_DEBATE_ROUNDS + 1):
            step(f"🥊 Round {rnd}/{MAX_DEBATE_ROUNDS}:", "")
            transcript = await self._debate_round(rnd, flagged_ids, stats, cumulative_transcript)

            cumulative_transcript += f"\n=== ROUND {rnd} ===\n{transcript}\n"
            self.debate_log.append(f"=== ROUND {rnd} ===\n{transcript}")

            # Print debate excerpt
            for line in transcript.split("\n")[:12]:
                if line.strip():
                    print(f"  {C.DIM}{line.strip()}{C.RESET}")
            print()

            # After each round ask agents to revise estimates
            if rnd < MAX_DEBATE_ROUNDS:
                print(f"  {C.CYAN}→ Agents re-estimating after round {rnd}...{C.RESET}")
                for role, finding in self.findings.items():
                    updated = await self._post_debate_reestimate(
                        role, finding, cumulative_transcript, flagged_ids
                    )
                    # Replace estimates for flagged hypotheses
                    self.stage1_estimates = [
                        e
                        for e in self.stage1_estimates
                        if not (e.agent_role == role and e.hypothesis_id in flagged_ids)
                    ]
                    self.stage1_estimates.extend(updated)

        # Recompute final market prices after debate
        print(f"\n  {C.CYAN}{C.BOLD}Final market prices after debate:{C.RESET}")
        for h in self.hypotheses:
            vals = [e.estimate for e in self.stage1_estimates if e.hypothesis_id == h.id]
            if vals:
                final = mean(vals)
                self.market_prices[h.id] = round(final, 4)
                print(f"    {h.id}: {final:.3f}")

    async def _post_debate_reestimate(
        self, role: str, finding: AgentFinding, debate_transcript: str, flagged_ids: list[str]
    ) -> list[MarketEstimate]:
        """Agent updates estimates after seeing debate AND all peer findings."""
        flagged_hyps = [h for h in self.hypotheses if h.id in flagged_ids]
        hyp_text = "\n".join([f"  {h.id}: {h.statement}" for h in flagged_hyps])

        # Build full peer findings context so every agent knows what others found
        peer_context = ""
        for r, f in self.findings.items():
            if r != role:
                excerpt = f.raw_text[:400].strip()
                peer_context += f"[{r}]: {excerpt}\n\n"

        system = (
            "You are a research agent in ORACLE's Evidence Market. "
            "Re-estimate probabilities after seeing the debate AND all peer findings. "
            "Respond ONLY with valid JSON — no markdown, no code fences."
        )
        user = f"""Full debate history so far:
{debate_transcript[-1500:]}

Your own original findings:
{finding.raw_text[:600]}

All other agents' findings (for context):
{peer_context}

Update your probability estimates for ONLY these disputed hypotheses.
They must sum to 1.0 among themselves.
{hyp_text}

Return ONLY valid JSON:
{{"estimates": [
  {{"hypothesis_id": "H1", "estimate": 0.XX, "rationale": "..."}}
]}}"""

        raw = await self.client.chat(role, system, user, temperature=0.3, json_mode=True)
        data = BedrockClient._robust_parse_json(raw)
        try:
            estimates = data.get("estimates", data.get("Estimates", []))
            results = []
            total = sum(e["estimate"] for e in estimates) or 1.0
            for e in estimates:
                results.append(
                    MarketEstimate(
                        agent_role=role,
                        model=MODELS[role],
                        hypothesis_id=e["hypothesis_id"],
                        estimate=round(e["estimate"] / total, 4),
                        confidence=0.7,
                        rationale=e.get("rationale", ""),
                    )
                )
            return results
        except Exception as ex:
            print(f"  {C.YELLOW}⚠ {role} re-estimate parse error: {ex}{C.RESET}")
            return []

    # ──────────────── PHASE 6: CLAIMS GENERATION ────────────────

    async def phase6_generate_claims(self) -> None:
        """Generate Bayesian claims seeded by final market prices."""
        banner("PHASE 6 — Bayesian Claims Generation", C.CYAN)

        # Build priors from market prices
        for h in self.hypotheses:
            price = self.market_prices.get(h.id, 0.5)
            alpha = price * BAYESIAN_K
            beta = (1 - price) * BAYESIAN_K
            post = alpha / (alpha + beta)
            var = (alpha * beta) / ((alpha + beta) ** 2 * (alpha + beta + 1))
            uncertainty = var**0.5

            self.claims.append(
                Claim(
                    statement=h.statement,
                    alpha=round(alpha, 3),
                    beta=round(beta, 3),
                    posterior=round(post, 4),
                    uncertainty=round(uncertainty, 4),
                    market_price=round(price, 4),
                )
            )
            print(f"\n  {C.BLUE}{C.BOLD}[{h.id}]{C.RESET} {h.statement[:70]}")
            print(f"    Market price: {price:.3f} → α={alpha:.1f}, β={beta:.1f}")
            print(f"    Posterior P = {post:.3f} ± {uncertainty:.3f}")

    # ──────────────── PHASE 7: DUAL VERIFICATION ────────────────

    async def _verify_claim(self, claim: Claim, path: str) -> str:
        """One verification path evaluates a claim."""
        role = "verifier_a" if path == "A" else "verifier_b"
        framework = (
            "Apply FORMAL LOGIC: Does the evidence logically entail the claim? "
            "Check for: invalid inference, unstated assumptions, overgeneralization."
            if path == "A"
            else "Apply EVIDENCE CHAIN TRACING: Does the source actually say what is claimed? "
            "Trace: source → excerpt → interpretation → claim. Flag any broken link."
        )

        system = (
            f"You are Verification Path {path} in ORACLE's dual-verification system. "
            f"{framework} "
            "Return verdict: VERIFIED, DISPUTED, or REJECTED with a brief reason."
        )
        evidence_text = "\n".join(
            finding.evidence_points[0] if finding.evidence_points else ""
            for finding in self.findings.values()
        )[:800]

        user = f"""Claim to verify:
"{claim.statement}"

Market consensus probability: {claim.market_price:.3f}
Posterior confidence: {claim.posterior:.3f} ± {claim.uncertainty:.3f}

Supporting evidence gathered:
{evidence_text}

Return your verdict as: VERIFIED | DISPUTED | REJECTED
Then 2 sentences of reasoning."""

        response = await self.client.chat(role, system, user, temperature=0.2, max_tokens=300)
        if "VERIFIED" in response.upper():
            return "VERIFIED"
        elif "REJECTED" in response.upper():
            return "REJECTED"
        return "DISPUTED"

    async def phase7_dual_verification(self) -> None:
        """Run Path A (Llama) and Path B (Mistral) in parallel for each claim."""
        banner("PHASE 7 — Dual Independent Verification", C.CYAN)
        print(f"  Path A: {MODELS['verifier_a'].split('.')[-1][:30]} (formal logic)")
        print(f"  Path B: {MODELS['verifier_b'].split('.')[-1][:30]} (evidence chain)\n")

        for claim in self.claims:
            va, vb = await asyncio.gather(
                self._verify_claim(claim, "A"),
                self._verify_claim(claim, "B"),
            )
            claim.verified_a = va
            claim.verified_b = vb

            # Convergence logic
            if va == "VERIFIED" and vb == "VERIFIED":
                claim.final_status = "✅ VERIFIED"
            elif "REJECTED" in [va, vb]:
                claim.final_status = "❌ REJECTED"
                claim.posterior = max(0.0, claim.posterior - 0.15)
            else:
                claim.final_status = "⚠️  COUNCIL_REVIEW"

            colour = (
                C.GREEN
                if "VERIFIED" in claim.final_status
                else (C.RED if "REJECTED" in claim.final_status else C.YELLOW)
            )
            print(f"  {colour}{C.BOLD}{claim.final_status}{C.RESET}")
            print(f"  {C.DIM}{claim.statement[:70]}{C.RESET}")
            print(f"    Path A: {va} | Path B: {vb}")
            print()

    # ──────────────── PHASE 8: COUNCIL ────────────────

    async def phase8_council(self) -> None:
        """Research Council: steelman minority + coherence audit."""
        banner("PHASE 8 — Research Council (Coherence & Steelman)", C.CYAN)

        claims_text = ""
        for i, c in enumerate(self.claims):
            claims_text += (
                f"\nClaim {i + 1}: {c.statement}\n"
                f"  Status: {c.final_status} | P={c.posterior:.3f} ± {c.uncertainty:.3f}\n"
            )

        market_text = ""
        for h in self.hypotheses:
            vals = [e.estimate for e in self.stage1_estimates if e.hypothesis_id == h.id]
            if vals:
                market_text += f"  {h.id}: market={self.market_prices.get(h.id, 0.5):.3f}, spread=[{min(vals):.2f}–{max(vals):.2f}]\n"

        system = (
            "You are the ORACLE Research Council. Your tasks:\n"
            "1. STEELMAN: Find the strongest version of any minority position that was NOT adopted in consensus\n"
            "2. COHERENCE: Are all verified claims mutually consistent? Flag any tensions\n"
            "3. COMPLETENESS: Does the research fully answer the original question? What's missing?\n"
            "Be concise and critical — not validating."
        )
        user = f"""Original research query: "{self.query}"

Verified claims:
{claims_text}

Evidence market results:
{market_text}

Provide council assessment in three sections:
1. STEELMAN MINORITY POSITIONS
2. COHERENCE AUDIT
3. COMPLETENESS GAPS

Be specific and critical. 400-600 words."""

        self.council_output = await self.client.chat(
            "council", system, user, temperature=0.4, max_tokens=900
        )

        for line in self.council_output.split("\n")[:20]:
            if line.strip():
                print(f"  {line}")

    # ──────────────── PHASE 9: JUDGE SYNTHESIS ────────────────

    async def phase9_synthesis(self) -> None:
        """Judge synthesizes the final research report."""
        banner("PHASE 9 — Judge: Final Research Synthesis", C.CYAN)
        step("Model:", MODELS["judge"])

        claims_text = ""
        for c in self.claims:
            claims_text += (
                f"\n• [{c.final_status}] {c.statement}\n"
                f"  Confidence: {c.posterior:.3f} ± {c.uncertainty:.3f} "
                f"(α={c.alpha}, β={c.beta})\n"
            )

        debate_summary = (
            "\n".join(self.debate_log)
            if self.debate_log
            else "No debate rounds required — market reached consensus."
        )

        system = (
            "You are the Judge and final synthesizer for ORACLE research. "
            "Produce a rigorous, structured research report. "
            "Integrate the verified claims, debate insights, and council assessment. "
            "Be honest about uncertainty — do not overstate confidence. "
            "Flag minority positions and completeness gaps."
        )
        user = f"""Research query: "{self.query}"

VERIFIED CLAIMS:
{claims_text}

DEBATE SUMMARY:
{debate_summary[:1200]}

COUNCIL ASSESSMENT:
{self.council_output[:800]}

Write the final research report with sections:
## Executive Summary
## Key Findings (with confidence levels)
## Evidence Quality Assessment
## Minority Positions & Caveats
## Completeness Gaps & Limitations
## Conclusion

800-1200 words. Be epistemically honest."""

        self.final_report = await self.client.chat(
            "judge", system, user, temperature=0.5, max_tokens=2000
        )

    # ──────────────── FINAL OUTPUT ────────────────

    def print_final_report(self) -> None:
        """Print the full final research report and cost breakdown."""
        banner("📄 FINAL RESEARCH REPORT", C.MAGENTA)
        print(self.final_report)

        # Cost breakdown
        banner("💰 SESSION COST BREAKDOWN", C.YELLOW)
        print(f"\n  {'Role':<15} {'Model':<35} {'In':<8} {'Out':<8} {'Cost':<10} {'Time'}")
        print(f"  {'─' * 15} {'─' * 35} {'─' * 8} {'─' * 8} {'─' * 10} {'─' * 6}")
        for log in self.client.call_log:
            model_short = log["model"].split(".")[-1][:33]
            print(
                f"  {log['role']:<15} {model_short:<35} {log['in_tokens']:<8} "
                f"{log['out_tokens']:<8} ${log['cost_usd']:<9.5f} {log['elapsed_s']}s"
            )
        print(f"\n  {C.BOLD}Total Session Cost: ${self.client.total_cost_usd:.5f}{C.RESET}")
        elapsed = time.time() - self.start_time
        print(f"  {C.BOLD}Total Time: {elapsed:.1f}s{C.RESET}")

        # Claims summary
        banner("🧮 CLAIM SUMMARY (Bayesian)", C.CYAN)
        for i, c in enumerate(self.claims):
            colour = (
                C.GREEN
                if "VERIFIED" in c.final_status
                else (C.RED if "REJECTED" in c.final_status else C.YELLOW)
            )
            print(f"\n  {colour}{c.final_status}{C.RESET}")
            print(f"  {c.statement}")
            print(f"  P = {c.posterior:.3f} ± {c.uncertainty:.3f}  (α={c.alpha}, β={c.beta})")


# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────


async def main() -> None:
    """Entry point — runs the full ORACLE 5-round debate pipeline via direct Bedrock."""

    print(f"\n{C.CYAN}{C.BOLD}ORACLE V3.0 — Live 5-Round Debate Test{C.RESET}")
    print(f"{C.DIM}Mode: Direct AWS Bedrock (boto3 Converse API)")
    print(f"Region: {AWS_REGION}")
    print(f"Session: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{C.RESET}\n")
    print(f"  {C.BLUE}Active Super-Models mapped (Maximum Diversity):{C.RESET}")
    print(f"    Director             → {DEEPSEEK_V3}")
    print(f"    Seat 1               → {NEMOTRON}")
    print(f"    Seat 2               → {KIMI_THINK}")
    print(f"    Seat 3               → {MINISTRAL_8B}")
    print(f"    Seat 4               → {QWEN_80B}")
    print(f"    Verifier A           → {GLM_5}")
    print(f"    Verifier B           → {MISTRAL_675B}")
    print(f"    Council              → {MINIMAX}")
    print(f"    Judge                → {QWEN_CODER}")

    # ── Query ──
    QUERY = (
        "What are the three biggest AI-related news stories from the last 48 hours (today's date is June 18, 2026)? "
        "Use only current sources, provide publication dates, statistics, expert commentary, and explain why each story matters."
    )

    print(f"  {C.MAGENTA}{C.BOLD}Query:{C.RESET} {QUERY}\n")
    print(f"  {C.BLUE}Max debate rounds: {MAX_DEBATE_ROUNDS}{C.RESET}")

    engine = OracleDebateEngine(query=QUERY)

    try:
        await engine.phase1_generate_hypotheses()
        await engine.phase2_investigate()
        await engine.phase3_market_stage1()
        stats, flagged = engine.phase4_aggregate_market()
        await engine.phase5_focused_debate(stats, flagged)
        await engine.phase6_generate_claims()
        await engine.phase7_dual_verification()
        await engine.phase8_council()
        await engine.phase9_synthesis()
        engine.print_final_report()

    except KeyboardInterrupt:
        print(f"\n{C.YELLOW}⚠ Test interrupted by user{C.RESET}")
    except Exception as e:
        print(f"\n{C.RED}{C.BOLD}❌ Fatal error: {e}{C.RESET}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
