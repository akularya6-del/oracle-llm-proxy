"""
ORACLE V3.0 — Live UI Server
=============================
Flask SSE server that streams real-time debate events to the browser UI.
"""

import asyncio
import json
import os
import queue
import sys
import threading
import time

from flask import Flask, Response, jsonify, request, send_from_directory
from flask_cors import CORS

# ─── Add tests dir to path so we can import the debate engine ───
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "tests"))

app = Flask(__name__, static_folder="ui", static_url_path="")
CORS(app)

# Global event queue — populated by debate thread, consumed by SSE
_event_queue: queue.Queue = queue.Queue()
_debate_running = False


# ─── SSE helper ────────────────────────────────────────────────
def _sse(event_type: str, data: dict) -> str:
    """Format a Server-Sent Event string."""
    payload = json.dumps({"type": event_type, "data": data, "ts": time.time()})
    return f"data: {payload}\n\n"


# ─── Patched print interceptor ─────────────────────────────────
class StreamCapture:
    """Intercepts stdout and emits SSE events for each line."""

    def __init__(self, q: queue.Queue):
        self._q = q
        self._orig = sys.stdout

    def write(self, text: str):
        try:
            self._orig.write(text)  # keep terminal output
        except (BrokenPipeError, OSError):
            pass # Ignore broken pipe if backgrounded

        if text.strip():
            self._q.put(_sse("log", {"line": text.rstrip("\n")}))

    def flush(self):
        try:
            self._orig.flush()
        except (BrokenPipeError, OSError):
            pass


# ─── Debate runner ─────────────────────────────────────────────
def _run_debate(query: str, rounds: int, mode: str, q: queue.Queue):
    """Run the ORACLE debate engine in a background thread."""
    global _debate_running
    _debate_running = True

    # Dynamically import and patch the engine
    import importlib

    # Redirect stdout to capture all print output
    capture = StreamCapture(q)
    sys.stdout = capture

    try:
        q.put(_sse("status", {"phase": "start", "query": query, "rounds": rounds, "mode": mode}))

        if mode == "deep_research":
            import tests.deep_research_engine as dre
            importlib.reload(dre)

            orig_run_round = dre.DeepResearchEngine.run_round

            async def patched_run_round(self, r):
                q.put(
                    _sse(
                        "phase",
                        {
                            "num": r,
                            "name": f"Deep Research (Round {r}/{rounds})",
                            "icon": "🔍",
                        },
                    )
                )
                return await orig_run_round(self, r)

            dre.DeepResearchEngine.run_round = patched_run_round

            engine = dre.DeepResearchEngine(query=query, rounds=rounds)

            async def _run_dr():
                await engine.execute()
                return engine

            eng = asyncio.run(_run_dr())

            # Send Cost Data
            log = eng.client.call_log
            total_cost = eng.client.total_cost_usd
            total_time = round(sum(r["elapsed_s"] for r in log), 1) if log else 0
            q.put(_sse("cost", {
                "total_usd": round(total_cost, 5),
                "total_time": total_time,
                "runs": [
                    {
                        "role": r["role"],
                        "model": r["model"].split(".")[-1][:20],
                        "cost": round(r["cost_usd"], 5),
                        "time": r["elapsed_s"],
                    }
                    for r in log
                ],
            }))

            # Send Report Data
            report_payload = {
                "query": query,
                "final_report": json.dumps(eng.handoff_package, indent=2),
                "council_output": "Deep Research Handoff Package Generated.",
                "market_summary": [],
                "debate_rounds": rounds,
                "total_cost": round(eng.client.total_cost_usd, 5),
                "hypotheses": []
            }
            q.put(_sse("report", report_payload))
            q.put(_sse("done", {"message": "Debate complete"}))
            return

        # Bayesian Mode Fallback
        import live_debate_test as ldt
        importlib.reload(ldt)
        ldt.MAX_DEBATE_ROUNDS = rounds

        # Monkey-patch the engine to emit structured events
        orig_phase1 = ldt.OracleDebateEngine.phase1_generate_hypotheses
        orig_phase2 = ldt.OracleDebateEngine.phase2_investigate
        orig_phase3 = ldt.OracleDebateEngine.phase3_market_stage1
        orig_phase4 = ldt.OracleDebateEngine.phase4_aggregate_market
        orig_phase5 = ldt.OracleDebateEngine.phase5_focused_debate
        orig_phase6 = ldt.OracleDebateEngine.phase6_generate_claims
        orig_phase7 = ldt.OracleDebateEngine.phase7_dual_verification
        orig_phase8 = ldt.OracleDebateEngine.phase8_council
        orig_phase9 = ldt.OracleDebateEngine.phase9_synthesis

        async def p1(self):
            q.put(
                _sse("phase", {"num": 1, "name": "Director: Hypothesis Generation", "icon": "🧠"})
            )
            return await orig_phase1(self)

        async def p2(self):
            q.put(
                _sse("phase", {"num": 2, "name": "Parallel Investigation (4 Seats)", "icon": "🔍"})
            )
            return await orig_phase2(self)

        async def p3(self):
            q.put(_sse("phase", {"num": 3, "name": "Evidence Market — Stage 1", "icon": "📊"}))
            return await orig_phase3(self)

        def p4(self):
            q.put(
                _sse("phase", {"num": 4, "name": "Market Aggregation & Disagreement", "icon": "⚖️"})
            )
            return orig_phase4(self)

        async def p5(self, *a, **kw):
            q.put(_sse("phase", {"num": 5, "name": "Focused Debate", "icon": "🥊"}))
            return await orig_phase5(self, *a, **kw)

        async def p6(self):
            q.put(_sse("phase", {"num": 6, "name": "Bayesian Claims Generation", "icon": "🧮"}))
            return await orig_phase6(self)

        async def p7(self):
            q.put(_sse("phase", {"num": 7, "name": "Dual Independent Verification", "icon": "✅"}))
            return await orig_phase7(self)

        async def p8(self):
            q.put(_sse("phase", {"num": 8, "name": "Council Audit", "icon": "🏛️"}))
            return await orig_phase8(self)

        async def p9(self):
            q.put(_sse("phase", {"num": 9, "name": "Final Synthesis", "icon": "⚡"}))
            return await orig_phase9(self)

        ldt.OracleDebateEngine.phase1_generate_hypotheses = p1
        ldt.OracleDebateEngine.phase2_investigate = p2
        ldt.OracleDebateEngine.phase3_market_stage1 = p3
        ldt.OracleDebateEngine.phase4_aggregate_market = p4
        ldt.OracleDebateEngine.phase5_focused_debate = p5
        ldt.OracleDebateEngine.phase6_generate_claims = p6
        ldt.OracleDebateEngine.phase7_dual_verification = p7
        ldt.OracleDebateEngine.phase8_council = p8
        ldt.OracleDebateEngine.phase9_synthesis = p9

        # Run debate
        engine = ldt.OracleDebateEngine(query=query)

        async def _run():
            await engine.phase1_generate_hypotheses()
            await engine.phase2_investigate()
            await engine.phase3_market_stage1()
            stats, flagged = engine.phase4_aggregate_market()
            await engine.phase5_focused_debate(stats, flagged)
            await engine.phase6_generate_claims()
            await engine.phase7_dual_verification()
            await engine.phase8_council()
            await engine.phase9_synthesis()
            return engine

        eng = asyncio.run(_run())

        # ── Bug Fix 1: use eng.claims (Claim dataclass) not eng.hypotheses (Hypothesis)
        claims_data = []
        for c in eng.claims:
            fs = c.final_status  # e.g. "✅ VERIFIED" / "❌ REJECTED" / "⚠️  COUNCIL_REVIEW"
            if "VERIFIED" in fs:
                verdict = "VERIFIED"
            elif "REJECTED" in fs:
                verdict = "REJECTED"
            else:
                verdict = "COUNCIL_REVIEW"
            a, b = c.alpha, c.beta
            denom = (a + b) ** 2 * (a + b + 1)
            unc = round((a * b / denom) ** 0.5, 3) if denom > 0 else 0.0
            claims_data.append(
                {
                    "statement": c.statement,
                    "status": verdict,
                    "confidence": round(c.posterior, 3),
                    "uncertainty": unc,
                    "alpha": round(a, 2),
                    "beta": round(b, 2),
                }
            )
        q.put(_sse("claims", {"claims": claims_data}))

        # ── Bug Fix 2: use eng.client.call_log (not eng.agent_runs which doesn't exist)
        log = eng.client.call_log
        total_cost = eng.client.total_cost_usd
        total_time = round(sum(r["elapsed_s"] for r in log), 1)
        q.put(
            _sse(
                "cost",
                {
                    "total_usd": round(total_cost, 5),
                    "total_time": total_time,
                    "runs": [
                        {
                            "role": r["role"],
                            "model": r["model"].split(".")[-1][:20],
                            "in_tok": r["in_tokens"],
                            "out_tok": r["out_tokens"],
                            "cost": round(r["cost_usd"], 5),
                            "time": r["elapsed_s"],
                        }
                        for r in log
                    ],
                },
            )
        )

        # ── Emit full research report for the Report Panel
        market_summary = []
        for c in eng.claims:
            fs = c.final_status
            if "VERIFIED" in fs:
                verdict = "VERIFIED"
            elif "REJECTED" in fs:
                verdict = "REJECTED"
            else:
                verdict = "COUNCIL_REVIEW"
            market_summary.append(
                {
                    "statement": c.statement,
                    "status": verdict,
                    "price": round(c.market_price, 3),
                    "confidence": round(c.posterior, 3),
                    "uncertainty": round(c.uncertainty, 3),
                    "alpha": round(c.alpha, 2),
                    "beta": round(c.beta, 2),
                }
            )

        q.put(
            _sse(
                "report",
                {
                    "query": query,
                    "final_report": eng.final_report,
                    "council_output": eng.council_output,
                    "market_summary": market_summary,
                    "debate_rounds": len(eng.debate_log),
                    "total_cost": round(eng.client.total_cost_usd, 5),
                    "hypotheses": [
                        {"id": h.id, "statement": h.statement, "prediction": h.prediction}
                        for h in eng.hypotheses
                    ],
                },
            )
        )

        q.put(_sse("done", {"message": "Debate complete"}))

    except Exception as e:
        import traceback

        q.put(_sse("error", {"message": str(e), "trace": traceback.format_exc()}))
    finally:
        sys.stdout = capture._orig
        _debate_running = False
        q.put(None)  # sentinel


# ─── Routes ────────────────────────────────────────────────────
@app.route("/")
def index():
    """Serve the UI."""
    return send_from_directory("ui", "index.html")


@app.route("/api/debate", methods=["POST"])
def start_debate():
    """Start a new debate and return 200."""
    global _debate_running
    if _debate_running:
        return jsonify({"error": "A debate is already running"}), 409

    body = request.get_json() or {}
    query = body.get("query", "").strip()
    rounds = int(body.get("rounds", 5))

    mode = body.get("mode", "bayesian")

    if not query:
        return jsonify({"error": "query is required"}), 400

    # Clear the queue
    while not _event_queue.empty():
        try:
            _event_queue.get_nowait()
        except Exception:
            break

    t = threading.Thread(target=_run_debate, args=(query, rounds, mode, _event_queue), daemon=True)
    t.start()

    return jsonify({"status": "started"})


@app.route("/api/stream")
def stream():
    """SSE endpoint — streams debate events to the browser."""

    def generate():
        # Heartbeat comment to keep connection alive
        yield ": heartbeat\n\n"
        while True:
            try:
                item = _event_queue.get(timeout=60)
                if item is None:
                    yield _sse("done", {"message": "stream closed"})
                    break
                yield item
            except queue.Empty:
                yield ": heartbeat\n\n"

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/status")
def status():
    """Return whether a debate is currently running."""
    return jsonify({"running": _debate_running})


if __name__ == "__main__":
    os.makedirs("ui", exist_ok=True)
    print("\n🔮 ORACLE V3.0 UI Server")
    print("   Open: http://localhost:5050\n")
    app.run(host="0.0.0.0", port=5050, debug=False, threaded=True)
