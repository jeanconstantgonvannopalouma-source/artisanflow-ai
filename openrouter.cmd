@echo off
setlocal
cd /d "%~dp0"

title OpenRouter - 13 API Keys - Claude Code

echo.
echo ==========================================
echo       OPENROUTER MULTI-KEY ROTATOR
echo ==========================================
echo.

node "%~dp0openrouter-rotator.js"

echo.
echo Le gestionnaire est termine.
pause