# SMC Tracker

A cryptocurrency trading alert tracker based on Smart Money Concepts (SMC). Parses structured SMC reports, monitors real-time prices via Binance WebSocket, and sends notifications when price levels are hit.

## Features

- **Multi-timeframe SMC reports** — Parse 5M / 15M / 1H / Structure alerts from `.txt` reports
- **Real-time monitoring** — Binance WebSocket price streaming with cross-above/cross-below trigger logic
- **Sweep buffer invalidation** — Automatically invalidates same-group alerts when sweep buffer is triggered
- **Web interface** — Upload reports (file or paste text), view status dashboard, start/stop tracker
- **TP1/TP2 filtering** — Mute TP alerts by default; toggle on/off (affects actual triggering, not just display)
- **Notifications** — Telegram Bot + Rich terminal alerts with sound
- **State persistence** — JSON-based state survives restarts

## Quick Start

```bash
# Install dependencies
uv sync

# CLI mode
uv run python -m src.main --report sample/sample1.txt

# Web mode
uv run python -m src.main --web              # http://localhost:8000
uv run python -m src.main --web --port 3000  # custom port

# Check status
uv run python -m src.main --status
```

## CLI Options

| Flag | Description |
|------|-------------|
| `--report <path>` | Load and start tracking a `.txt` SMC report |
| `--status` | Show current tracking status |
| `--web` | Start web interface |
| `--port <n>` | Web server port (default: 8000) |
| `--show-tp` | Enable TP1/TP2 alert triggering (muted by default) |

## Architecture

Single asyncio process with modular design:

| Module | Role |
|--------|------|
| `src/parser.py` | `.txt` report parsing → Alert dataclass |
| `src/engine.py` | Price trigger logic + group invalidation |
| `src/ws_client.py` | Binance WebSocket real-time price stream |
| `src/notifier.py` | Telegram Bot + Rich terminal notifications |
| `src/state.py` | JSON state persistence (`data/state.json`) |
| `src/config.py` | `.env` configuration loading |
| `src/web.py` | FastAPI web interface |
| `src/templates/index.html` | Web UI template (dark theme) |
| `src/main.py` | CLI entry point |

## Configuration

Copy `.env.example` to `.env` and set:

```
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

## License

MIT
