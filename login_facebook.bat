@echo off
setlocal
cd /d "%~dp0"
title Facebook Interactive Login Helper
color 09

echo ============================================================
echo   Facebook Engine: Interactive Login ^& Checkpoint Helper
echo ============================================================
echo.

set PYTHONUNBUFFERED=1

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

set "PY_EXE=python"
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
)

"%PY_EXE%" -u discord_agent/facebook_engine/login.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Process exited with error code %errorlevel%.
)
echo.
pause
