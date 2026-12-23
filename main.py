"""
SCOUT: Autonomous AI Lead Generation & Business Intelligence Agent
Entry point for CLI commands, FastAPI backend, and Streamlit Dashboard.
"""
import sys
import argparse
import subprocess
import logging

# Ensure UTF-8 output on Windows consoles to support icons and symbols
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from config.settings import settings
from database.db import get_db_context, init_db
from workflows.pipeline import ScoutPipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("SCOUT")


def run_cli_discovery(location: str, service: str, limit: int = 5):
    """Executes business discovery directly from terminal."""
    logger.info(f"Triggering SCOUT Pipeline: Location='{location}', Service='{service}'")
    init_db()
    with get_db_context() as db:
        pipeline = ScoutPipeline()
        result = pipeline.run_pipeline(
            db=db,
            location=location,
            agency_service=service,
            total_limit=limit
        )
        print("\n" + "=" * 60)
        print(f"🎯 SCOUT DISCOVERY RESULTS FOR: {location.upper()}")
        print("=" * 60)
        print(f"Total Discovered: {result['total_discovered']}")
        print(f"High Priority Leads: {result['high_priority_count']}")
        print(f"No-Website Opportunities: {result['no_website_count']}")
        print("-" * 60)
        for lead in result["leads"]:
            biz = lead.business
            web_display = biz.website_url if biz.website_url else "NO WEBSITE FOUND"
            print(f"• [{lead.priority.upper()} | {lead.lead_score}/100] {biz.name}")
            print(f"  Category: {biz.category} | Phone: {biz.phone or 'N/A'}")
            print(f"  Website: {web_display}")
            print(f"  Reason: {lead.qualification_reason}\n")


def launch_dashboard():
    """Starts the Streamlit SaaS Dashboard."""
    logger.info("Launching SCOUT Streamlit Dashboard on http://localhost:8501...")
    cmd = [sys.executable, "-m", "streamlit", "run", "dashboard/app.py"]
    subprocess.run(cmd)


def launch_api(port: int = 8000):
    """Starts the FastAPI backend using Uvicorn."""
    import uvicorn
    logger.info(f"Starting SCOUT FastAPI server on http://localhost:{port}...")
    uvicorn.run("api.main:app", host="0.0.0.0", port=port, reload=True)


def show_status():
    """Prints current system, API, and database status."""
    print("\n" + "=" * 50)
    print("🚀 SCOUT SYSTEM & INTEGRATION STATUS")
    print("=" * 50)
    print(f"App Name: {settings.APP_NAME}")
    print(f"Database: {settings.DATABASE_URL}")
    print(f"Reports Path: {settings.REPORTS_DIR}")
    print("-" * 50)
    places_ok = bool(settings.GOOGLE_PLACES_API_KEY and not settings.GOOGLE_PLACES_API_KEY.startswith("your_"))
    print(f"Google Places API : {'✅ Configured' if places_ok else '🟡 Sandbox Mode (Ready for local testing)'}")
    openai_ok = bool(settings.OPENAI_API_KEY and not settings.OPENAI_API_KEY.startswith("your_"))
    print(f"OpenAI API        : {'✅ Configured' if openai_ok else '⚪ Heuristic Fallback'}")
    pagespeed_ok = bool(settings.GOOGLE_PAGESPEED_API_KEY and not settings.GOOGLE_PAGESPEED_API_KEY.startswith("your_"))
    print(f"PageSpeed API     : {'✅ Configured' if pagespeed_ok else '⚪ Free Public Tier Active'}")
    print("=" * 50 + "\n")


def run_cli_chat():
    """Starts interactive terminal chat with SCOUT AI Agent."""
    from agents.chat_agent import ChatAssistantAgent
    init_db()
    agent = ChatAssistantAgent()
    pending_action = None
    print("\n" + "=" * 60)
    print("🤖 SCOUT AI AGENT TERMINAL CHAT")
    print("Type your commands in plain English (e.g. 'Show leads with score > 70', 'exit' to quit)")
    print("=" * 60 + "\n")

    with get_db_context() as db:
        while True:
            try:
                user_msg = input("SCOUT Operator > ").strip()
                if not user_msg:
                    continue
                if user_msg.lower() in ["exit", "quit", "q"]:
                    print("Exiting SCOUT Chat. Goodbye!\n")
                    break
                result = agent.handle_message(db, user_msg, pending_action=pending_action)
                pending_action = result.get("pending_action")
                print("\nSCOUT Agent:")
                print(result.get("response", ""))
                print("-" * 60 + "\n")
            except (KeyboardInterrupt, EOFError):
                print("\nSession ended.")
                break


def main():
    parser = argparse.ArgumentParser(description="SCOUT AI Lead Generation Platform")
    subparsers = parser.add_subparsers(dest="command")

    # Discover Command
    discover_parser = subparsers.add_parser("discover", help="Run automated lead discovery")
    discover_parser.add_argument("--location", default="Dubai, UAE", help="Target location (e.g. 'Dubai, UAE')")
    discover_parser.add_argument("--service", default="Website Design & Development", help="Agency service")
    discover_parser.add_argument("--limit", type=int, default=5, help="Number of leads to discover")

    # Dashboard Command
    subparsers.add_parser("dashboard", help="Launch Streamlit SaaS Web Dashboard")

    # API Command
    api_parser = subparsers.add_parser("api", help="Launch FastAPI REST server")
    api_parser.add_argument("--port", type=int, default=8000, help="Port to bind API server")

    # Chat Command
    subparsers.add_parser("chat", help="Launch interactive CLI AI chat assistant")

    # Status Command
    subparsers.add_parser("status", help="Display system and credentials status")

    args = parser.parse_args()

    if args.command == "discover":
        run_cli_discovery(args.location, args.service, args.limit)
    elif args.command == "dashboard":
        launch_dashboard()
    elif args.command == "api":
        launch_api(args.port)
    elif args.command == "chat":
        run_cli_chat()
    elif args.command == "status":
        show_status()
    else:
        # Default behavior: show status & brief guide
        show_status()
        print("Usage:")
        print("  python main.py discover --location 'Dubai, UAE' --service 'Website Design'")
        print("  python main.py dashboard   (Launch Streamlit Web UI)")
        print("  python main.py api         (Launch FastAPI Backend)")
        print("  python main.py chat        (Interactive AI Chat Assistant)")
        print("  python main.py status      (Check API key status)\n")


if __name__ == "__main__":
    main()
