@echo off
cd /d %~dp0
echo Installing backend dependencies...
cd backend
python -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt
cd ..\desktop
echo Installing desktop dependencies...
npm install
echo Done.
pause
