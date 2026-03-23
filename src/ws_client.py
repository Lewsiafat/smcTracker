from __future__ import annotations

import asyncio
import json
import logging
from typing import Callable, Awaitable

import websockets

from src.config import BINANCE_WS_URL

logger = logging.getLogger(__name__)

MAX_RECONNECT_DELAY = 60


async def connect_and_stream(
    symbol: str,
    on_price: Callable[[float], Awaitable[None]],
) -> None:
    stream_symbol = symbol.lower()
    url = f"{BINANCE_WS_URL}/{stream_symbol}@trade"
    reconnect_delay = 1

    while True:
        try:
            logger.info(f"Connecting to {url}")
            async with websockets.connect(url) as ws:
                reconnect_delay = 1
                logger.info(f"Connected. Streaming {symbol} trades.")
                async for message in ws:
                    data = json.loads(message)
                    price = float(data["p"])
                    await on_price(price)
        except (
            websockets.ConnectionClosed,
            websockets.InvalidStatusCode,
            OSError,
        ) as e:
            logger.warning(
                f"WebSocket disconnected: {e}. "
                f"Reconnecting in {reconnect_delay}s..."
            )
            await asyncio.sleep(reconnect_delay)
            reconnect_delay = min(reconnect_delay * 2, MAX_RECONNECT_DELAY)
        except asyncio.CancelledError:
            logger.info("WebSocket stream cancelled")
            break
