@echo off
setlocal
cd /d "%~dp0"
title Reddit Interactive Login Helper
color 0B

echo ============================================================
echo   Reddit Engine: Interactive Login Helper
echo ============================================================
echo.

set PYTHONUNBUFFERED=1

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

python -u discord_agent/reddit_engine/login.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Process exited with error code %errorlevel%.
)
echo.
pause
