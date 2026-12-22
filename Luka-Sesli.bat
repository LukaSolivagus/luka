@echo off
rem LUKA - sesli oturum: "Luka" deyip konus
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py --voice-session
) else (
    echo Sanal ortam bulunamadi: .venv
    pause
)
