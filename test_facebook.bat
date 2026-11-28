@echo off
setlocal
cd /d "%~dp0"
title Facebook Engine Test Post
color 0B

echo ============================================================
echo   Facebook Engine: Dry-Run Post Simulation
echo ============================================================
echo.

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

python discord_agent/facebook_engine/test_post.py --dry-run
echo.
pause
