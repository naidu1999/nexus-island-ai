@echo off
cd /d %~dp0
cd desktop
if not exist node_modules (
  echo Installing desktop dependencies...
  npm install
)
start "" cmd /c "cd ..\backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8765"
timeout /t 3 >nul
npm start
