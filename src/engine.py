from __future__ import annotations

import logging
from typing import Any, Callable, Awaitable

from src.parser import Alert
from src.state import mark_triggered, mark_invalidated, save_state

logger = logging.getLogger(__name__)


class TriggerEngine:
    def __init__(
        self,
        alerts: list[Alert],
        state: dict[str, Any],
        on_trigger: Callable[[Alert, float], Awaitable[None]] | None = None,
        muted_types: set[str] | None = None,
    ):
        self.alerts = alerts
        self.state = state
        self.on_trigger = on_trigger
        self.muted_types: set[str] = muted_types or set()
        self._prev_price: float | None = None

    def get_active_alerts(self) -> list[Alert]:
        return [
            a for a in self.alerts
            if a.status == "active" and a.alert_type not in self.muted_types
        ]

    async def on_price(self, price: float) -> list[Alert]:
        triggered: list[Alert] = []

        if self._prev_price is None:
            self._prev_price = price
            return triggered

        for alert in self.get_active_alerts():
            hit = False
            if alert.condition == "cross_above":
                hit = self._prev_price < alert.price <= price
            elif alert.condition == "cross_below":
                hit = self._prev_price > alert.price >= price

            if hit:
                alert.status = "triggered"
                mark_triggered(self.state, alert.id)
                triggered.append(alert)
                logger.info(f"Alert #{alert.id} triggered @ {price}")

                # Sweep buffer invalidates same-group alerts
                if alert.alert_type == "sweep_buffer":
                    self._invalidate_group(alert)

                if self.on_trigger:
                    await self.on_trigger(alert, price)

        self._prev_price = price
        return triggered

    def _invalidate_group(self, sweep_alert: Alert) -> None:
        for alert in self.alerts:
            if (
                alert.id != sweep_alert.id
                and alert.group == sweep_alert.group
                and alert.status == "active"
            ):
                alert.status = "invalidated"
                mark_invalidated(
                    self.state,
                    alert.id,
                    f"sweep_buffer #{sweep_alert.id} triggered",
                )
                logger.info(
                    f"Alert #{alert.id} invalidated (sweep #{sweep_alert.id})"
                )
