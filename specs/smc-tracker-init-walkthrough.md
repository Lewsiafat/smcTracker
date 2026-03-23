# SMC Tracker 初始實作 — Walkthrough

- **分支:** `chore/smc-tracker-init`
- **日期:** 2026-03-23

## 變更摘要
從零搭建 SMC Tracker 專案。實作完整的 SMC 報告解析、Binance WebSocket 即時價格監控、觸發判斷引擎（含同組失效邏輯）、Telegram Bot + Rich 終端通知，以及 JSON 狀態持久化。使用 uv 管理依賴。

## 修改的檔案
- `pyproject.toml` — 專案元資料與依賴宣告（websockets, python-telegram-bot, python-dotenv, rich）
- `uv.lock` — uv 鎖定檔
- `.gitignore` — 排除 .env、data/、__pycache__、.venv
- `.env.example` — 環境變數範本（Binance WS URL、Telegram token/chat ID、音效開關）
- `CLAUDE.md` — 專案說明、開發指令、架構概覽
- `sample/sample1.txt` — BTC/USDT SMC 分層報告範例（20 個提醒）
- `src/__init__.py` — 套件初始化
- `src/config.py` — .env 設定載入，定義 DATA_DIR / STATE_FILE 路徑
- `src/parser.py` — SMC 報告解析器，將 .txt 轉為 Alert dataclass 列表 + ReportMeta
- `src/state.py` — JSON 狀態持久化（init/load/save/mark_triggered/mark_invalidated）
- `src/engine.py` — TriggerEngine 類別，cross_above/cross_below 判斷 + sweep_buffer 同組失效
- `src/ws_client.py` — Binance WebSocket 連線，指數退避自動重連
- `src/notifier.py` — Telegram Bot 訊息格式化 + Rich Panel 終端輸出 + macOS 音效
- `src/main.py` — asyncio CLI 入口（--report 啟動監控 / --status 顯示狀態）
- `specs/smc-tracker-init.md` — 任務規格文件
- `docs/plans/2026-03-23-smc-tracker-design.md` — 設計文件

## 技術細節
- **Parser** 使用正則逐行掃描，追蹤級別（5M/15M/1H/Structure）和方向（short/long）上下文，自動推斷 alert_type 和 group
- **Engine** 維護 prev_price / current_price，每次價格更新遍歷 active alerts 判斷穿越。sweep_buffer 觸發時會將同 group 其他 alerts 標記 invalidated
- **WebSocket** 使用 Binance `<symbol>@trade` stream，斷線後指數退避重連（1s → 2s → 4s → ... → 60s max）
- **Notifier** 延遲 import telegram.Bot 避免未安裝時報錯，發送失敗只 warning 不中斷
- **State** 每次觸發即時寫入 JSON，重啟後自動恢復已觸發/已失效狀態
