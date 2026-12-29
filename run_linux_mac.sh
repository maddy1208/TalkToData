#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
  echo "[ERROR] Virtual environment .venv not found."
  echo "Run ./setup_linux_mac.sh first."
  exit 1
fi

echo "Launching TalkToData..."
exec .venv/bin/python -m streamlit run app.py
