@echo off
setlocal
cd /d "%~dp0"
title YouTube Engine: Interactive Login Helper
color 0C

echo ============================================================
echo   YouTube Engine: Interactive Google / YouTube Login Helper
echo ============================================================
echo.
echo [*] Working directory: %CD%
echo.

set PYTHONUNBUFFERED=1

REM Activate the venv inside discord_agent subfolder
if exist "discord_agent\venv\Scripts\activate.bat" (
    echo [*] Activating Python virtualenv...
    call discord_agent\venv\Scripts\activate.bat
) else (
    echo [!] No venv found - using system Python
)

echo [*] Starting login helper...
echo.

REM Run from the discord_agent package root so imports resolve correctly
cd /d "%~dp0discord_agent"
python -u youtube_engine\login.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Process exited with error code %errorlevel%.
    echo         Check that playwright is installed: pip install playwright
    echo         And browsers are installed: playwright install chromium
)
echo.
pause

