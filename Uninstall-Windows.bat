@echo off
cd /d %~dp0
call Stop-Windows.bat
rmdir /s /q desktop\node_modules 2>nul
rmdir /s /q backend\.venv 2>nul
echo Uninstalled dependencies. User data remains in %USERPROFILE%\.nexus-island-ai
pause
