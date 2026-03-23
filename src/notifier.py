from __future__ import annotations

import asyncio
import logging
import platform
from datetime import datetime

from rich.console import Console
from rich.panel import Panel

from src.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, ALERT_SOUND
from src.parser import Alert

logger = logging.getLogger(__name__)
console = Console()


def _format_telegram_message(alert: Alert, trigger_price: float) -> str:
    now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    return (
        f"{alert.title}\n\n"
        f"{alert.content}\n\n"
        f"📊 觸發價格：{trigger_price:,.2f}\n"
        f"🕐 時間：{now}"
    )


async def send_telegram(alert: Alert, trigger_price: float) -> None:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.debug("Telegram not configured, skipping")
        return

    try:
        from telegram import Bot

        bot = Bot(token=TELEGRAM_BOT_TOKEN)
        message = _format_telegram_message(alert, trigger_price)
        await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message)
        logger.info(f"Telegram sent for alert #{alert.id}")
    except Exception as e:
        logger.warning(f"Telegram send failed for alert #{alert.id}: {e}")


def print_terminal(alert: Alert, trigger_price: float) -> None:
    now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
    level_color = {
        "5M": "cyan",
        "15M": "yellow",
        "1H": "red",
        "Structure": "magenta",
    }.get(alert.level, "white")

    panel = Panel(
        f"{alert.content}\n\n"
        f"[bold]觸發價格：{trigger_price:,.2f}[/bold]\n"
        f"時間：{now}",
        title=f"[bold {level_color}]{alert.title}[/]",
        border_style=level_color,
        expand=False,
    )
    console.print(panel)


def play_sound() -> None:
    if not ALERT_SOUND:
        return
    try:
        if platform.system() == "Darwin":
            asyncio.get_event_loop().run_in_executor(
                None,
                lambda: __import__("subprocess").run(
                    ["afplay", "/System/Library/Sounds/Glass.aiff"],
                    capture_output=True,
                ),
            )
        else:
            print("\a", end="", flush=True)
    except Exception:
        print("\a", end="", flush=True)


async def notify(alert: Alert, trigger_price: float) -> None:
    print_terminal(alert, trigger_price)
    play_sound()
    await send_telegram(alert, trigger_price)
