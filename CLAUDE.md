# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SMC Tracker — 基於 Smart Money Concepts (SMC) 的加密貨幣交易提醒追蹤系統。

核心流程：
1. 解析 SMC 分層報告（含多時間級別的 POI、掃蕩緩衝、TP 目標）
2. 監控標的價格是否進入 POI zone 或 position
3. 追蹤目標狀態（POI 接近、掃蕩緩衝觸及、TP 到達）
4. 目標命中時發送提醒通知

## SMC Report Structure

報告按時間級別分層，每層包含做空組與做多組：
- **5M (Scalp)** — 極短線
- **15M (日內波段)** — 日內交易
- **1H (波段級/最後防線)** — 波段交易
- **關鍵結構監控** — Weak High/Strong High/Weak Low 突破

每個提醒包含：價格觸發點、觸發條件（上穿/下穿）、標題、內容（含 SL/TP/失效條件）。

## Data Format

範例報告見 `sample/sample1.txt`，格式為純文字結構化資料，包含：
- 標的與當前價格
- 分層提醒列表（編號、價格、條件、標題、內容）
- 備註（觸發規則、失效處理）

## Development

```bash
# Install dependencies
uv sync

# Run tracker (CLI)
uv run python -m src.main --report sample/sample1.txt

# Check status
uv run python -m src.main --status

# Run web interface
uv run python -m src.main --web              # default port 8000
uv run python -m src.main --web --port 3000  # custom port
```

## Architecture

單一 asyncio process，模組分工：
- `src/parser.py` — .txt 報告解析 → Alert dataclass
- `src/engine.py` — 價格觸發判斷（cross_above/cross_below）+ 同組失效
- `src/ws_client.py` — Binance WebSocket 即時價格串流
- `src/notifier.py` — Telegram Bot + Rich 終端通知
- `src/state.py` — JSON 狀態持久化（data/state.json）
- `src/config.py` — .env 設定載入
- `src/web.py` — FastAPI Web 介面（上傳報告、狀態查看、TP 篩選）
- `src/templates/index.html` — Web UI 模板
- `src/main.py` — CLI 入口（含 --web 模式）
