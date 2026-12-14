@echo off
title JAX Dynamic Island Assistant
cd /d "%~dp0"

echo ==================================================================
echo         ⚡ JAX - WINDOWS 11 DYNAMIC ISLAND DESKTOP OVERLAY
echo ==================================================================
echo.
echo Launching JAX Dynamic Island...
echo Hotkey: Press Ctrl + Shift + Space anytime to summon Voice Mode!
echo.

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0dynamic_island_assistant.py"
) else (
    python "%~dp0dynamic_island_assistant.py"
)

if errorlevel 1 (
    echo.
    echo [Error] Failed to launch JAX Dynamic Island.
    pause
)
