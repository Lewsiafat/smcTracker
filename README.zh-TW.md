# SMC Tracker

基於 Smart Money Concepts (SMC) 的加密貨幣交易提醒追蹤系統。解析結構化 SMC 報告，透過 Binance WebSocket 監控即時價格，當價格觸及目標時發送通知。

## 功能特色

- **多時間級別 SMC 報告** — 解析 5M / 15M / 1H / 結構監控的 `.txt` 報告
- **即時監控** — Binance WebSocket 價格串流，支援上穿/下穿觸發邏輯
- **掃蕩緩衝失效** — 掃蕩緩衝觸發時自動失效同組其他提醒
- **Web 介面** — 上傳報告（檔案或貼上文字）、狀態儀表板、啟動/停止追蹤
- **TP1/TP2 篩選** — 預設靜音 TP 提醒；可即時切換，影響實際觸發邏輯
- **通知** — Telegram Bot + Rich 終端提醒（含音效）
- **狀態持久化** — JSON 狀態檔，重啟後保留

## 快速開始

```bash
# 安裝依賴
uv sync

# CLI 模式
uv run python -m src.main --report sample/sample1.txt

# Web 模式
uv run python -m src.main --web              # http://localhost:8000
uv run python -m src.main --web --port 3000  # 自訂 port

# 查看狀態
uv run python -m src.main --status
```

## CLI 參數

| 參數 | 說明 |
|------|------|
| `--report <path>` | 載入並開始追蹤 `.txt` SMC 報告 |
| `--status` | 顯示目前追蹤狀態 |
| `--web` | 啟動 Web 介面 |
| `--port <n>` | Web 伺服器 port（預設：8000） |
| `--show-tp` | 啟用 TP1/TP2 提醒觸發（預設靜音） |

## 架構

單一 asyncio process，模組分工：

| 模組 | 職責 |
|------|------|
| `src/parser.py` | `.txt` 報告解析 → Alert dataclass |
| `src/engine.py` | 價格觸發判斷 + 同組失效 |
| `src/ws_client.py` | Binance WebSocket 即時價格串流 |
| `src/notifier.py` | Telegram Bot + Rich 終端通知 |
| `src/state.py` | JSON 狀態持久化（`data/state.json`） |
| `src/config.py` | `.env` 設定載入 |
| `src/web.py` | FastAPI Web 介面 |
| `src/templates/index.html` | Web UI 模板（深色主題） |
| `src/main.py` | CLI 入口 |

## 設定

複製 `.env.example` 為 `.env` 並設定：

```
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

## 授權

MIT
