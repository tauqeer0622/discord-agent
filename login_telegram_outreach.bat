@echo off
title Telegram 2-Step Outreach Account Login
cd /d "%~dp0discord_agent"
echo =========================================================
echo    Telegram 2-Step Outreach Account Interactive Login
echo =========================================================
python -m telegram_engine.login
pause
