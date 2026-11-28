@echo off
setlocal
cd /d "%~dp0"
title Instagram Interactive Login Helper
color 0D

echo ============================================================
echo   Instagram Engine: Interactive Login Helper
echo ============================================================
echo.

set PYTHONUNBUFFERED=1

if exist "discord_agent\venv\Scripts\activate.bat" (
    call discord_agent\venv\Scripts\activate.bat
) else if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

python -u discord_agent/instagram_engine/login.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Process exited with error code %errorlevel%.
)
echo.
pause
