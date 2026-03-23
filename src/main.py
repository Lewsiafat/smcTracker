from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from rich.console import Console
from rich.table import Table

from src.parser import parse_report
from src.state import init_state, load_state, apply_state_to_alerts, get_active_alerts
from src.engine import TriggerEngine
from src.notifier import notify
from src.ws_client import connect_and_stream

console = Console()
logger = logging.getLogger("smc_tracker")


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def show_status():
    state = load_state()
    if not state:
        console.print("[red]No state file found. Run with --report first.[/red]")
        return

    console.print(f"[bold]Report:[/bold] {state.get('report_file', 'N/A')}")
    console.print(f"[bold]Symbol:[/bold] {state.get('symbol', 'N/A')}")
    console.print(f"[bold]Loaded at:[/bold] {state.get('loaded_at', 'N/A')}")
    console.print()

    table = Table(title="Alert Status")
    table.add_column("ID", style="cyan", width=4)
    table.add_column("Status", width=12)
    table.add_column("Details", style="dim")

    for alert_id, info in sorted(
        state.get("alerts", {}).items(), key=lambda x: int(x[0])
    ):
        status = info.get("status", "unknown")
        style = {"active": "green", "triggered": "yellow", "invalidated": "red"}.get(
            status, "white"
        )
        details = ""
        if "triggered_at" in info:
            details = f"at {info['triggered_at']}"
        elif "reason" in info:
            details = info["reason"]
        table.add_row(alert_id, f"[{style}]{status}[/{style}]", details)

    console.print(table)


async def run_tracker(report_path: str, show_tp: bool = False):
    meta, alerts = parse_report(report_path)

    console.print(f"[bold green]SMC Tracker[/bold green]")
    console.print(f"Symbol: [bold]{meta.symbol}[/bold]  Price: ~{meta.current_price:,.0f}")
    console.print(f"Report: {meta.raw_file}  Date: {meta.report_date}")
    console.print()

    state = init_state(report_path, meta.symbol, alerts)
    alerts = apply_state_to_alerts(state, alerts)
    active = get_active_alerts(alerts)

    console.print(f"Total alerts: {len(alerts)}  Active: [bold green]{len(active)}[/bold green]")

    if not active:
        console.print("[yellow]No active alerts remaining.[/yellow]")
        return

    # Display active alerts
    table = Table(title="Active Alerts")
    table.add_column("ID", style="cyan", width=4)
    table.add_column("Level", width=6)
    table.add_column("Type", width=14)
    table.add_column("Price", justify="right", width=10)
    table.add_column("Condition", width=12)
    table.add_column("Title")

    for a in active:
        table.add_row(
            str(a.id), a.level, a.alert_type,
            f"{a.price:,.0f}", a.condition, a.title,
        )
    console.print(table)
    console.print()
    console.print("[bold]Connecting to Binance WebSocket...[/bold]")

    muted = set() if show_tp else {"tp1", "tp2"}
    engine = TriggerEngine(alerts=alerts, state=state, on_trigger=notify, muted_types=muted)
    if muted:
        console.print("[dim]TP1/TP2 alerts muted (use --show-tp to enable)[/dim]")
    await connect_and_stream(meta.symbol, engine.on_price)


def run_web(host: str = "0.0.0.0", port: int = 8000):
    import uvicorn
    from src.web import app
    console.print(f"[bold green]SMC Tracker Web[/bold green] — http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")


def main():
    setup_logging()

    parser = argparse.ArgumentParser(description="SMC Tracker")
    parser.add_argument("--report", type=str, help="Path to SMC report .txt file")
    parser.add_argument("--status", action="store_true", help="Show current tracking status")
    parser.add_argument("--web", action="store_true", help="Start web interface")
    parser.add_argument("--port", type=int, default=8000, help="Web server port (default: 8000)")
    parser.add_argument("--show-tp", action="store_true", help="Enable TP1/TP2 alert triggering (default: muted)")
    args = parser.parse_args()

    if args.status:
        show_status()
        return

    if args.web:
        run_web(port=args.port)
        return

    if not args.report:
        parser.print_help()
        sys.exit(1)

    try:
        asyncio.run(run_tracker(args.report, show_tp=args.show_tp))
    except KeyboardInterrupt:
        console.print("\n[yellow]Tracker stopped.[/yellow]")


if __name__ == "__main__":
    main()
