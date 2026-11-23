@echo off
title Fruit Ninja CV - Neon Hand Gesture Edition
cd /d "%~dp0"
echo ==================================================
echo   Fruit Ninja CV - Neon Hand Gesture Edition
echo ==================================================
echo Starting game...
python game_engine.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Game exited with error code %ERRORLEVEL%.
    pause
)
