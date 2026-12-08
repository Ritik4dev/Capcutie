# CLAUDE.md — Fast Context Bootstrap

Read [`AGENTS.md`](AGENTS.md) and [`AI_QUICKSTART_STATE.json`](AI_QUICKSTART_STATE.json) first, then use [`SYMBOL_MAP.md`](SYMBOL_MAP.md) to jump straight to exact line numbers without scanning multi-thousand-line files.

Quick check in PowerShell 5.1:
```powershell
$env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -u tests\verify_studio.py
```
For full architectural background and Phase 1–14 changelog, see [`STUDIO_HANDOFF_GUIDE.md`](STUDIO_HANDOFF_GUIDE.md).
