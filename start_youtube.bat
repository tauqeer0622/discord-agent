@echo off
setlocal
cd /d "%~dp0"
title SpikeSignals - YouTube Live Chat Autonomous Engine
color 0A

echo ============================================================
echo   SpikeSignals - YouTube Live Chat Autonomous Engine
echo   Continuous Multi-Tab Live Stream Promotion (24/7)
echo ============================================================
echo.
echo [*] Working directory: %CD%
echo.

set PYTHONUNBUFFERED=1

REM Run the autonomous engine from discord_agent root
cd /d "%~dp0discord_agent"
python -u youtube_engine\run_standalone.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Process exited with error code %errorlevel%.
)

echo.
pause

