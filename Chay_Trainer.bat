@echo off
:: Tu xin quyen Administrator neu chua co
net session >nul 2>&1
if %errorlevel% neq 0 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel% neq 0 (
  echo Chua cai Python. Tai tai https://www.python.org/downloads/ ^(nho tick "Add Python to PATH"^).
  pause
  exit /b 1
)
python -c "import numpy" >nul 2>nul || python -m pip install -r requirements.txt
start "" pythonw trainer.py
