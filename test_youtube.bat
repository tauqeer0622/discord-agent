@echo off
setlocal
cd /d "%~dp0"
title YouTube Engine: Live Chat & SpikeSignals Promo Test
color 0C

echo ============================================================
echo   YouTube Engine: Live Stream Detection & Promo Test
echo ============================================================
echo.

set PYTHONUNBUFFERED=1

cd /d "%~dp0discord_agent"
python -u youtube_engine\test_post.py --dry-run

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Process exited with error code %errorlevel%.
)

echo.
pause

