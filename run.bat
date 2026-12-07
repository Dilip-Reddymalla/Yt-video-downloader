@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo ERROR: Python is not installed or not on PATH.
        echo Install Python from https://python.org and re-run this file.
        pause
        exit /b 1
    )
)

call .venv\Scripts\activate.bat

python -c "import yt_dlp, ttkbootstrap" 2>nul
if errorlevel 1 (
    echo Installing dependencies...
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies.
        pause
        exit /b 1
    )
)

python app.py

pause
