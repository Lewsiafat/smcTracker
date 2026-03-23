# SMC Tracker 初始實作

- **分支:** `chore/smc-tracker-init`
- **日期:** 2026-03-23

## 描述
根據設計文件 (`docs/plans/2026-03-23-smc-tracker-design.md`) 搭建 SMC Tracker 專案骨架與所有核心模組。使用 Python asyncio 架構，透過 Binance WebSocket 即時監控價格，觸發 SMC 報告中的提醒條件時發送 Telegram 通知與終端輸出。

## 任務清單
- [x] 建立專案基礎設施（pyproject.toml、requirements.txt、.gitignore、.env.example）
- [x] 實作 `src/config.py` — .env 設定管理（Telegram token、chat ID、Binance WS URL、音效開關）
- [x] 實作 `src/parser.py` — SMC 報告解析器（.txt → Alert dataclass 列表），含 sample1.txt 測試驗證
- [x] 實作 `src/state.py` — JSON 狀態持久化（讀寫已觸發/失效提醒、啟動時載入跳過已處理項目）
- [x] 實作 `src/engine.py` — 觸發判斷引擎（cross_above/cross_below 邏輯、同組失效處理）
- [x] 實作 `src/ws_client.py` — Binance WebSocket 客戶端（即時價格推送、斷線指數退避重連）
- [x] 實作 `src/notifier.py` — 通知發送器（Telegram Bot 格式化訊息 + 終端 rich 輸出 + macOS 音效）
- [x] 實作 `src/main.py` — asyncio 入口（CLI 參數解析 --report/--status、串接所有模組）
- [x] 端對端測試 — 用 sample1.txt 驗證完整流程（解析 → 模擬價格 → 觸發 → 通知）
- [x] 更新 CLAUDE.md — 加入建置指令與啟動方式
