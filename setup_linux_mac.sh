#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "=========================================="
echo "  TalkToData - Linux/macOS Setup"
echo "=========================================="

PYTHON_CMD=""
if command -v python3 >/dev/null 2>&1; then
  if python3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" 2>/dev/null; then
    PYTHON_CMD="python3"
  fi
elif command -v python >/dev/null 2>&1; then
  if python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" 2>/dev/null; then
    PYTHON_CMD="python"
  fi
fi

if [ -z "$PYTHON_CMD" ]; then
  echo "[ERROR] Python 3.10+ is required but was not found."
  echo "Ubuntu/Debian: sudo apt update && sudo apt install python3 python3-venv python3-pip"
  echo "macOS (Homebrew): brew install python@3.11"
  exit 1
fi

echo "[OK] Using Python: $($PYTHON_CMD --version)"

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/4] Creating virtual environment (.venv)..."
  "$PYTHON_CMD" -m venv .venv
else
  echo "[1/4] Reusing existing virtual environment (.venv)."
fi

echo "[2/4] Installing dependencies from requirements.txt..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

echo "[3/4] Running self-checks..."
.venv/bin/python scripts/self_check.py

echo "[4/4] Running automated tests..."
.venv/bin/python scripts/run_tests.py

echo
echo "Setup complete! Launching TalkToData..."
exec .venv/bin/python -m streamlit run app.py
