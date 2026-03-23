from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config import DATA_DIR, STATE_FILE
from src.parser import Alert


def _ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_state() -> dict[str, Any]:
    if not STATE_FILE.exists():
        return {}
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state: dict[str, Any]):
    _ensure_data_dir()
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def init_state(report_file: str, symbol: str, alerts: list[Alert]) -> dict[str, Any]:
    existing = load_state()

    # If same report file, preserve existing alert statuses
    if existing.get("report_file") == report_file:
        return existing

    state = {
        "report_file": report_file,
        "loaded_at": datetime.now().astimezone().isoformat(),
        "symbol": symbol,
        "alerts": {str(a.id): {"status": "active"} for a in alerts},
    }
    save_state(state)
    return state


def mark_triggered(state: dict[str, Any], alert_id: int) -> None:
    state["alerts"][str(alert_id)] = {
        "status": "triggered",
        "triggered_at": datetime.now().astimezone().isoformat(),
    }
    save_state(state)


def mark_invalidated(state: dict[str, Any], alert_id: int, reason: str) -> None:
    state["alerts"][str(alert_id)] = {
        "status": "invalidated",
        "reason": reason,
    }
    save_state(state)


def apply_state_to_alerts(state: dict[str, Any], alerts: list[Alert]) -> list[Alert]:
    alert_states = state.get("alerts", {})
    for alert in alerts:
        saved = alert_states.get(str(alert.id), {})
        status = saved.get("status", "active")
        alert.status = status
        if status == "triggered" and saved.get("triggered_at"):
            alert.triggered_at = datetime.fromisoformat(saved["triggered_at"])
    return alerts


def get_active_alerts(alerts: list[Alert]) -> list[Alert]:
    return [a for a in alerts if a.status == "active"]
