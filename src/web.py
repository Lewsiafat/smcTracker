from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, APIRouter, UploadFile, File, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from src.parser import parse_report, Alert, ReportMeta
from src.state import init_state, load_state, apply_state_to_alerts, get_active_alerts, save_state
from src.engine import TriggerEngine
from src.notifier import notify
from src.ws_client import connect_and_stream

logger = logging.getLogger("smc_tracker.web")

BASE_DIR = Path(__file__).parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
templates.env.filters["basename"] = lambda p: Path(p).name if p else ""

app = FastAPI(title="SMC Tracker")
router = APIRouter()

PREFIX = "/smc-tracker"

# Global tracker state
_tracker_task: asyncio.Task | None = None
_current_meta: ReportMeta | None = None
_current_alerts: list[Alert] = []
_current_engine: TriggerEngine | None = None
_current_report_path: str | None = None
_show_tp: bool = False  # TP1/TP2 alert enable flag (affects triggering)

TP_TYPES = {"tp1", "tp2"}


def _get_status_summary() -> dict[str, Any]:
    state = load_state()
    if not state:
        return {"loaded": False}

    alert_states = state.get("alerts", {})
    counts = {"active": 0, "triggered": 0, "invalidated": 0}
    for info in alert_states.values():
        s = info.get("status", "active")
        if s in counts:
            counts[s] += 1

    return {
        "loaded": True,
        "report_file": state.get("report_file", "N/A"),
        "symbol": state.get("symbol", "N/A"),
        "loaded_at": state.get("loaded_at", "N/A"),
        "counts": counts,
        "alerts": alert_states,
    }


def _build_alert_list(show_tp: bool = False) -> list[dict[str, Any]]:
    """Build alert list for display, optionally filtering TP alerts."""
    state = load_state()
    if not state or not _current_alerts:
        # Fallback: build from state file only
        if not state:
            return []
        alert_states = state.get("alerts", {})
        result = []
        for alert_id, info in sorted(alert_states.items(), key=lambda x: int(x[0])):
            result.append({
                "id": alert_id,
                "status": info.get("status", "active"),
                "triggered_at": info.get("triggered_at", ""),
                "reason": info.get("reason", ""),
                "level": "",
                "direction": "",
                "alert_type": "",
                "price": "",
                "condition": "",
                "title": "",
                "content": "",
            })
        return result

    alerts = list(_current_alerts)
    alerts = apply_state_to_alerts(state, alerts)

    result = []
    for a in alerts:
        if not show_tp and a.alert_type in ("tp1", "tp2"):
            continue
        result.append({
            "id": str(a.id),
            "status": a.status,
            "triggered_at": a.triggered_at.isoformat() if a.triggered_at else "",
            "reason": "",
            "level": a.level,
            "direction": a.direction,
            "alert_type": a.alert_type,
            "price": f"{a.price:,.0f}",
            "condition": a.condition,
            "title": a.title,
            "content": a.content,
        })
    return result


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    summary = _get_status_summary()
    alerts = _build_alert_list(show_tp=_show_tp)
    is_running = _tracker_task is not None and not _tracker_task.done()

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "summary": summary,
            "alerts": alerts,
            "is_running": is_running,
            "show_tp": _show_tp,
            "current_report": _current_report_path,
        },
    )


@router.post("/upload")
async def upload_report(file: UploadFile = File(...)):
    global _current_meta, _current_alerts, _current_report_path

    # Stop existing tracker
    await _stop_tracker()

    # Save uploaded file
    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    save_path = UPLOAD_DIR / filename
    content = await file.read()
    save_path.write_bytes(content)

    # Parse and init
    try:
        meta, alerts = parse_report(str(save_path))
        state = init_state(str(save_path), meta.symbol, alerts)
        _current_meta = meta
        _current_alerts = alerts
        _current_report_path = str(save_path)
        apply_state_to_alerts(state, alerts)
    except Exception as e:
        logger.error(f"Failed to parse report: {e}")
        return RedirectResponse(url=f"{PREFIX}/?error=parse_failed", status_code=303)

    return RedirectResponse(url=f"{PREFIX}/", status_code=303)


@router.post("/paste")
async def paste_report(request: Request):
    global _current_meta, _current_alerts, _current_report_path

    form = await request.form()
    text = form.get("content", "").strip()
    if not text:
        return RedirectResponse(url=f"{PREFIX}/?error=empty_paste", status_code=303)

    await _stop_tracker()

    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_pasted.txt"
    save_path = UPLOAD_DIR / filename
    save_path.write_text(text, encoding="utf-8")

    try:
        meta, alerts = parse_report(str(save_path))
        state = init_state(str(save_path), meta.symbol, alerts)
        _current_meta = meta
        _current_alerts = alerts
        _current_report_path = str(save_path)
        apply_state_to_alerts(state, alerts)
    except Exception as e:
        logger.error(f"Failed to parse pasted report: {e}")
        return RedirectResponse(url=f"{PREFIX}/?error=parse_failed", status_code=303)

    return RedirectResponse(url=f"{PREFIX}/", status_code=303)


@router.post("/start")
async def start_tracker():
    global _tracker_task, _current_engine

    if _tracker_task and not _tracker_task.done():
        return RedirectResponse(url=f"{PREFIX}/", status_code=303)

    if not _current_meta or not _current_alerts:
        return RedirectResponse(url=f"{PREFIX}/?error=no_report", status_code=303)

    state = load_state()
    active = get_active_alerts(_current_alerts)

    if not active:
        return RedirectResponse(url=f"{PREFIX}/?error=no_active", status_code=303)

    muted = set() if _show_tp else TP_TYPES
    _current_engine = TriggerEngine(alerts=_current_alerts, state=state, on_trigger=notify, muted_types=muted)
    _tracker_task = asyncio.create_task(
        connect_and_stream(_current_meta.symbol, _current_engine.on_price)
    )
    logger.info(f"Tracker started for {_current_meta.symbol}")

    return RedirectResponse(url=f"{PREFIX}/", status_code=303)


@router.post("/stop")
async def stop_tracker():
    await _stop_tracker()
    return RedirectResponse(url=f"{PREFIX}/", status_code=303)


async def _stop_tracker():
    global _tracker_task, _current_engine
    if _tracker_task and not _tracker_task.done():
        _tracker_task.cancel()
        try:
            await _tracker_task
        except asyncio.CancelledError:
            pass
    _tracker_task = None
    _current_engine = None
    logger.info("Tracker stopped")


@router.post("/toggle-tp")
async def toggle_tp(request: Request):
    global _show_tp
    form = await request.form()
    _show_tp = form.get("show_tp") == "true"

    # Update running engine immediately
    if _current_engine is not None:
        _current_engine.muted_types = set() if _show_tp else TP_TYPES

    redirect_url = f"{PREFIX}/?show_tp=true" if _show_tp else f"{PREFIX}/"
    return RedirectResponse(url=redirect_url, status_code=303)


@router.get("/api/status")
async def api_status():
    summary = _get_status_summary()
    alerts = _build_alert_list(show_tp=_show_tp)
    is_running = _tracker_task is not None and not _tracker_task.done()
    return {
        "summary": summary,
        "alerts": alerts,
        "is_running": is_running,
        "show_tp": _show_tp,
    }


app.include_router(router, prefix=PREFIX)
