@echo off
setlocal EnableExtensions
title TalkToData Setup (Windows)

cd /d "%~dp0"
echo ==========================================
echo   TalkToData - Automatic Windows Setup
echo ==========================================

set "PYTHON_CMD="
where py >nul 2>&1
if %errorlevel% equ 0 (
    py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
    if %errorlevel% equ 0 set "PYTHON_CMD=py -3"
)

if "%PYTHON_CMD%"=="" (
    where python >nul 2>&1
    if %errorlevel% equ 0 (
        python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
        if %errorlevel% equ 0 set "PYTHON_CMD=python"
    )
)

if "%PYTHON_CMD%"=="" (
    echo [ERROR] Python 3.10+ was not found on PATH.
    echo Download Python from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

echo [OK] Using Python: %PYTHON_CMD%

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creating virtual environment (.venv)...
    %PYTHON_CMD% -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [1/4] Reusing existing virtual environment (.venv).
)

echo [2/4] Installing dependencies from requirements.txt...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Dependency installation failed.
    pause
    exit /b 1
)

echo [3/4] Running self-checks...
".venv\Scripts\python.exe" scripts\self_check.py
if %errorlevel% neq 0 (
    echo [ERROR] Self-check failed.
    pause
    exit /b 1
)

echo [4/4] Running automated tests...
".venv\Scripts\python.exe" scripts\run_tests.py
if %errorlevel% neq 0 (
    echo [ERROR] Tests failed. Fix errors before launching.
    pause
    exit /b 1
)

echo.
echo Setup complete! Launching TalkToData...
".venv\Scripts\python.exe" -m streamlit run app.py
