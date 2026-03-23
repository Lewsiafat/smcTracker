from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass
class Alert:
    id: int
    level: str  # "5M" | "15M" | "1H" | "Structure"
    direction: str  # "short" | "long" | "monitor"
    alert_type: str  # "poi" | "sweep_buffer" | "tp1" | "tp2" | "structure"
    price: float
    condition: str  # "cross_above" | "cross_below"
    title: str
    content: str
    group: str  # e.g. "5M_short", "1H_long", "Structure"
    status: str = "active"  # "active" | "triggered" | "invalidated"
    triggered_at: Optional[datetime] = None


@dataclass
class ReportMeta:
    symbol: str
    current_price: float
    report_date: str
    raw_file: str


def _detect_alert_type(title: str) -> str:
    title_lower = title.lower()
    if "掃蕩緩衝" in title or "sweep" in title_lower:
        return "sweep_buffer"
    if "tp2" in title_lower or "tp2" in title:
        return "tp2"
    if "tp1" in title_lower or "tp1" in title:
        return "tp1"
    if "poi" in title_lower or "poi" in title:
        return "poi"
    return "structure"


def _parse_condition(condition_text: str) -> str:
    if "上穿" in condition_text:
        return "cross_above"
    if "下穿" in condition_text:
        return "cross_below"
    raise ValueError(f"Unknown condition: {condition_text}")


def _parse_price(price_text: str) -> float:
    return float(price_text.replace(",", "").strip())


def parse_report(file_path: str | Path) -> tuple[ReportMeta, list[Alert]]:
    text = Path(file_path).read_text(encoding="utf-8")

    # Parse header metadata
    symbol_match = re.search(r"^(\S+)\s+永續合約", text, re.MULTILINE)
    symbol = symbol_match.group(1).replace("/", "") if symbol_match else "BTCUSDT"

    price_match = re.search(r"當前價格：~?([\d,]+)", text)
    current_price = _parse_price(price_match.group(1)) if price_match else 0.0

    date_match = re.search(r"日期：(\S+\s+\S+\s+\S+)", text)
    report_date = date_match.group(1).strip() if date_match else ""

    meta = ReportMeta(
        symbol=symbol,
        current_price=current_price,
        report_date=report_date,
        raw_file=str(file_path),
    )

    # Detect current level and direction context
    current_level = "Structure"
    current_direction = "monitor"

    level_patterns = {
        "5M": re.compile(r"【5M\s*級別"),
        "15M": re.compile(r"【15M\s*級別"),
        "1H": re.compile(r"【1H\s*級別"),
        "Structure": re.compile(r"【關鍵結構監控】"),
    }

    # Split into lines and track context
    lines = text.split("\n")
    alerts: list[Alert] = []
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        # Update level context
        for level, pattern in level_patterns.items():
            if pattern.search(line):
                current_level = level
                current_direction = "monitor"
                break

        # Update direction context
        if "做空組" in line:
            current_direction = "short"
        elif "做多組" in line:
            current_direction = "long"

        # Parse alert block
        alert_match = re.match(r"提醒\s*(\d+)：(.+)", line)
        if alert_match:
            alert_id = int(alert_match.group(1))
            alert_name = alert_match.group(2).strip()

            price = 0.0
            condition = "cross_above"
            title = ""
            content = ""

            # Read subsequent indented lines
            j = i + 1
            while j < len(lines) and (lines[j].startswith("  ") or lines[j].strip() == ""):
                field_line = lines[j].strip()
                if not field_line:
                    j += 1
                    continue

                if field_line.startswith("價格："):
                    price = _parse_price(field_line.split("：", 1)[1])
                elif field_line.startswith("觸發條件："):
                    condition = _parse_condition(field_line.split("：", 1)[1])
                elif field_line.startswith("標題："):
                    title = field_line.split("：", 1)[1].strip()
                elif field_line.startswith("內容："):
                    content = field_line.split("：", 1)[1].strip()
                j += 1

            direction = current_direction
            level = current_level
            if level == "Structure":
                direction = "monitor"

            group = f"{level}_{direction}" if level != "Structure" else "Structure"
            alert_type = _detect_alert_type(title or alert_name)

            alerts.append(Alert(
                id=alert_id,
                level=level,
                direction=direction,
                alert_type=alert_type,
                price=price,
                condition=condition,
                title=title,
                content=content,
                group=group,
                status="active",
            ))

            i = j
            continue

        i += 1

    return meta, alerts
