@echo off
setlocal EnableExtensions
title TalkToData

cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment .venv not found.
    echo Run setup_windows.bat first.
    pause
    exit /b 1
)

echo Launching TalkToData...
".venv\Scripts\python.exe" -m streamlit run app.py
