# SMC Tracker 設計文件

日期：2026-03-23

## 概述

基於 Smart Money Concepts (SMC) 的加密貨幣交易提醒追蹤系統。解析 SMC 分層報告，透過 Binance WebSocket 即時監控價格，觸發條件命中時透過 Telegram Bot 和終端發送通知。

## 需求

| 項目 | 決定 |
|------|------|
| 資料來源 | 上傳 .txt 檔案 |
| 價格源 | Binance WebSocket 即時推送 |
| 通知管道 | Telegram Bot + 終端輸出（含音效） |
| 技術棧 | Python (asyncio) |
| 運行方式 | 本機開發 → 雲端部署 |
| 狀態持久化 | JSON 檔案 |

## 架構

單一 asyncio 腳本，所有邏輯在同一個 process。

```
┌─────────────────────────────────────────────┐
│              SMC Tracker (asyncio)           │
│                                             │
│  ┌──────────┐   ┌──────────┐   ┌─────────┐  │
│  │  Parser  │──▶│  Engine  │──▶│ Notifier│  │
│  │ (.txt →  │   │ (價格 vs │   │ (TG Bot │  │
│  │  alerts) │   │  alerts) │   │ + 終端)  │  │
│  └──────────┘   └────▲─────┘   └─────────┘  │
│                      │                       │
│                ┌─────┴─────┐                 │
│                │ WebSocket │                 │
│                │ (Binance) │                 │
│                └───────────┘                 │
│                                             │
│  ┌──────────────────────────────┐            │
│  │  State Store (JSON file)    │            │
│  │  已觸發提醒 / 活動提醒列表    │            │
│  └──────────────────────────────┘            │
└─────────────────────────────────────────────┘
```

## 模組設計

### parser.py — SMC 報告解析器

解析上傳的 .txt 報告，轉為結構化 Alert 物件列表。

- 以 `提醒 N：` 為分隔，逐一解析每個提醒
- 從 `觸發條件：` 判斷 cross_above / cross_below
- 從所在區塊和子區塊推斷 level、direction、group
- 從標題關鍵字推斷 alert_type

### engine.py — 觸發判斷引擎

接收即時價格，遍歷 active alerts，檢查觸發條件。

觸發判斷邏輯：
```
對每個 active alert:
  if alert.condition == "cross_above":
    triggered = prev_price < alert.price <= current_price
  elif alert.condition == "cross_below":
    triggered = prev_price > alert.price >= current_price
```

觸發後的動作：
1. 將 alert 標記為 triggered，記錄 triggered_at
2. 如果是 sweep_buffer 類型 → 同 group 其他 alerts 標記 invalidated
3. 呼叫 notifier 發送通知
4. 寫入 state JSON 檔

每次觸發只通知一次（報告備註要求「僅觸發一次」）。

### ws_client.py — Binance WebSocket 客戶端

使用 `wss://stream.binance.com:9443/ws/<symbol>@trade` stream。

- 從報告提取交易對（如 BTC/USDT → btcusdt）
- 收到每筆成交價後，送入 engine 判斷
- 斷線自動重連（指數退避，最多 60 秒）

### notifier.py — 通知發送器

**Telegram Bot：**
```
⚡ 5M Short POI 接近

價格進入 5M 做空 POI (68,350-68,500 / Weak High)
切 1M 觀察長上影線 + CHoCH 轉空
SL 68,700 / TP1 68,000 / TP2 67,800

📊 觸發價格：68,350.50
🕐 時間：2026-03-23 14:32:15 UTC+8
```

- 發送失敗時 log warning 但不中斷程式

**終端輸出：**
- 用 rich 或純 print 顯示彩色提醒
- 觸發時播放系統音效（macOS afplay 或 bell）
- 啟動時顯示載入的提醒數量和監控狀態

### state.py — 狀態管理

JSON 檔案讀寫，記錄已觸發/失效的提醒。

```json
{
  "report_file": "sample1.txt",
  "loaded_at": "2026-03-23T12:30:00+08:00",
  "symbol": "BTCUSDT",
  "alerts": {
    "1": {"status": "triggered", "triggered_at": "2026-03-23T14:32:15+08:00"},
    "2": {"status": "active"},
    "5": {"status": "invalidated", "reason": "sweep_buffer_triggered"}
  }
}
```

啟動時載入 state.json，跳過已觸發/已失效的提醒，只監控 active 的。

### config.py — 設定管理

從 .env 載入設定。

## 資料模型

```python
@dataclass
class Alert:
    id: int                    # 提醒編號 (1-20)
    level: str                 # "5M" | "15M" | "1H" | "Structure"
    direction: str             # "short" | "long" | "monitor"
    alert_type: str            # "poi" | "sweep_buffer" | "tp1" | "tp2" | "structure"
    price: float               # 觸發價格
    condition: str             # "cross_above" | "cross_below"
    title: str                 # 提醒標題
    content: str               # 提醒內容（含 SL/TP/失效說明）
    group: str                 # 同組識別 (e.g. "5M_short")
    status: str                # "active" | "triggered" | "invalidated"
    triggered_at: Optional[datetime]
```

### 同組失效邏輯

當 sweep_buffer 類型的 alert 被觸發時，將同 group 的其他 alerts 標記為 invalidated。

## 專案結構

```
smcTracker/
├── src/
│   ├── __init__.py
│   ├── main.py          # 入口，asyncio event loop
│   ├── parser.py        # SMC 報告解析器
│   ├── engine.py        # 觸發判斷引擎
│   ├── ws_client.py     # Binance WebSocket 客戶端
│   ├── notifier.py      # Telegram + 終端通知
│   ├── state.py         # JSON 狀態讀寫
│   └── config.py        # 設定管理 (.env 載入)
├── sample/
│   └── sample1.txt      # 範例報告
├── data/
│   └── state.json       # 運行時狀態（gitignore）
├── .env                 # 敏感設定（gitignore）
├── .env.example         # 設定範例
├── requirements.txt     # 依賴列表
├── pyproject.toml       # 專案元資料
└── CLAUDE.md
```

## 依賴

```
websockets           # Binance WebSocket 連線
python-telegram-bot  # Telegram 通知
python-dotenv        # .env 載入
rich                 # 終端美化輸出（optional）
```

## 啟動方式

```bash
# 載入報告並開始監控
python -m src.main --report sample/sample1.txt

# 查看目前狀態
python -m src.main --status
```
