@echo off
title Windows 11 Dynamic Island Assistant
cd /d "%~dp0"

echo ==================================================================
echo         WINDOWS 11 DYNAMIC ISLAND DESKTOP OVERLAY
echo ==================================================================
echo.
echo Launching Dynamic Island Assistant...
echo Hotkey: Press Ctrl + Shift + Space anytime to summon Voice Mode!
echo.

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0dynamic_island_assistant.py"
) else (
    python "%~dp0dynamic_island_assistant.py"
)

if errorlevel 1 (
    echo.
    echo [Notice] Make sure required packages are installed:
    echo pip install PyQt6 psutil pyttsx3 SpeechRecognition requests
    pause
)
