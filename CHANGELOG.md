# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/).

## [0.2.0] - 2026-03-23

### Added
- Web interface (FastAPI) with file upload, paste text, and live status dashboard
- TP1/TP2 alert muting — toggle on/off, affects actual triggering (not just display)
- `--web` and `--port` CLI options to launch web server
- `--show-tp` CLI flag to enable TP1/TP2 alerts (muted by default)
- `/api/status` JSON endpoint for programmatic access
- Auto-refresh (5s) when tracker is running in web UI

## [0.1.0] - 2026-03-23

### Added
- Initial scaffold: parser, engine, ws_client, notifier, state, config
- SMC report parsing (.txt format) with multi-timeframe support (5M/15M/1H/Structure)
- Binance WebSocket real-time price streaming
- Cross-above / cross-below trigger logic with sweep buffer group invalidation
- Telegram Bot + Rich terminal notifications
- JSON state persistence
- CLI entry point (`--report`, `--status`)
