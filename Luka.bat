@echo off
rem LUKA - kisayol: sanal ortamdaki Python ile arayuzu baslatir
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    start "" ".venv\Scripts\python.exe" main.py --gui
) else (
    echo Sanal ortam bulunamadi: .venv
    echo Once: python -m venv .venv
    pause
)
