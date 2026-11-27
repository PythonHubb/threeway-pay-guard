@echo off
title ThreeWay Pay Guard
cd /d "%~dp0"

rem ---- First start only: create the virtual environment and install the packages ----
if exist ".venv\Scripts\python.exe" goto ready
echo First start: preparing the app. This takes about 1 minute...
py -3 -m venv .venv 2>nul
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Python was not found. Install Python 3.10 or newer from https://www.python.org
    echo and tick "Add python.exe to PATH" during the installation. Then run start.bat again.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Installing the packages failed. Check your internet connection and run start.bat again.
    rmdir /s /q .venv
    pause
    exit /b 1
)

:ready
rem ---- First start only: create the database with fictional demo data (no accounts) ----
if not exist "data\threeway.db" ".venv\Scripts\python.exe" main.py init-db --seed

rem ---- Open the browser a few seconds after the server starts ----
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:5000"
echo.
echo Keep this window open while you use the app. Close it (or press Ctrl+C) to stop the app.
echo.
".venv\Scripts\python.exe" run_web.py
pause
