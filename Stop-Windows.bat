@echo off
cd /d %~dp0
taskkill /F /IM electron.exe >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq uvicorn*" >nul 2>&1
echo Stopped Nexus Island AI.
pause
