import argparse
import asyncio

from oracle.config import get_settings


async def run_research_session(
    query: str, domain: str, mode: str = "convergent", session_id: str | None = None
):
    """
    Temporary mock runner to test the CLI entrypoint.
    In Phase 2, this will instantiate the LangGraph compiled workflow.
    """
    settings = get_settings()
    print("============================================================")
    print(" ORACLE V3.0 ")
    print("============================================================")
    print(f"Query:  {query}")
    print(f"Domain: {domain}")
    print(f"Mode:   {mode}")
    print("============================================================")
    print("[System] Initializing LangGraph workflow...")
    print(f"[System] Connecting to db: {settings.db.DATABASE_URL}")
    await asyncio.sleep(1)
    print("[System] Setup complete. Awaiting Phase 2 implementation for execution loop.")
    print("============================================================")


def main():
    parser = argparse.ArgumentParser(
        description="ORACLE V3.0 - Autonomous Research Operating System"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Research command
    research_parser = subparsers.add_parser("research", help="Start a new research session")
    research_parser.add_argument("query", type=str, help="The research query or topic")
    research_parser.add_argument(
        "--domain", type=str, default="general", help="Domain of the research"
    )
    research_parser.add_argument(
        "--mode",
        type=str,
        choices=["convergent", "divergent", "hybrid"],
        default="convergent",
        help="Research mode",
    )

    # Resume command
    resume_parser = subparsers.add_parser("resume", help="Resume an existing research session")
    resume_parser.add_argument("session_id", type=str, help="Session UUID to resume")

    args = parser.parse_args()

    if args.command == "research":
        asyncio.run(run_research_session(args.query, args.domain, args.mode))
    elif args.command == "resume":
        print(f"Resuming session: {args.session_id}")
        asyncio.run(run_research_session("Resumed Query", "unknown", session_id=args.session_id))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
