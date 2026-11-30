@echo off
title Cloudflare Tunnel - Discord & Growth Command Center
cd /d "%~dp0"

set "CF_EXE=C:\Program Files (x86)\cloudflared\cloudflared.exe"
if not exist "%CF_EXE%" (
    where cloudflared >nul 2>&1
    if %errorlevel% equ 0 (
        set "CF_EXE=cloudflared"
    ) else (
        echo [ERROR] cloudflared.exe not found!
        echo Please ensure Cloudflare Tunnel is installed.
        pause
        exit /b 1
    )
)

echo ========================================================
echo   Launching Cloudflare Tunnel for Command Center (Port 10000)
echo ========================================================
echo.
echo Make sure the Command Center is running in another window:
echo (Double-click start_bot.bat or run: python -m discord_agent.main)
echo.
echo Starting tunnel... Your public HTTPS link will appear below:
echo --------------------------------------------------------
"%CF_EXE%" tunnel --url http://localhost:10000
pause
