@echo off
setlocal
cd /d "%~dp0"
title Instagram Engine Test Comment
color 0E

echo ============================================================
echo   Instagram Engine: Dry-Run Comment Simulation
echo ============================================================
echo.

if exist "discord_agent\venv\Scripts\activate.bat" (
    call discord_agent\venv\Scripts\activate.bat
) else if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

python discord_agent/instagram_engine/test_comment.py
echo.
pause
