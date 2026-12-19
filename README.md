# Nexus Island AI

A Windows desktop Dynamic Island plus a permission-based AI desktop agent.

This project combines:
- A floating Dynamic Island UI (Electron) inspired by Islet.
- A permission-based AI agent backend (FastAPI + Python) inspired by Freefall.

## Status

Phase 1-3 implemented and tested:
- Floating Dynamic Island (collapsed pill + expanded panel), system tray, show/hide, global shortcut.
- FastAPI backend with chat, planning, agent run loop, permissions, audit log, memory, emergency stop.
- Permission manager (grant/deny/revoke per capability).
- Risk classifier (low/medium/high) and approval gating for medium/high actions.
- Emergency stop independent of AI reasoning.
- Three operating modes: fully-enabled, island-only, fully-disabled.

Not yet implemented/tested (planned phases 4-8):
- Native screen capture on Windows without a display server (mss works on Windows).
- Voice input/output (optional deps).
- Browser automation (Playwright) wiring.
- Windows installer build (electron-builder, run on Windows).
- Full computer-control safety approvals UI.

## Requirements

- Node.js 22+ (for Electron)
- Python 3.11+ (for backend)
- Windows 10/11 for the final app (developed/tested on Linux for backend logic only)

## Windows scripts

- `Install-Windows.bat`: install dependencies (run once).
- `Start-Windows.bat`: start the backend and the desktop app.
- `Stop-Windows.bat`: stop the app and backend.
- `Uninstall-Windows.bat`: remove installed dependencies.

"Start with Windows" can be toggled in Settings or the tray menu. It uses the normal user startup folder. No administrator rights needed.

## Run (development)

Backend:
```
cd backend
python -m venv .venv
.venv\Scripts\activate   (Windows)  or  source .venv/bin/activate
pip install -r requirements.txt
set NEXUS_DATA_DIR=%USERPROFILE%\.nexus-island-ai
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Desktop:
```
cd desktop
npm install
npm start
```

## Tests

Backend:
```
cd backend
python -m pytest tests/ -q
```

Desktop syntax check:
```
cd desktop
npm run check
```

## Security

See the security requirements in the project prompt. Key points:
- Runs with normal user privileges. No auto-elevation.
- Every sensitive capability needs an explicit permission.
- High-risk actions require approval.
- Emergency stop works even if the AI backend is unresponsive (independent flag).
- All actions are written to an audit log.

## Limitations

- Electron cannot run in this build environment (no display server, no GUI libs), so the UI was syntax-checked only, not visually tested. Test it on Windows.
- Windows installer (.exe) must be built on Windows with `npm run dist`.
- Voice and full browser automation are stubbed.
