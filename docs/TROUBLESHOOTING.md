# TalkToData — Troubleshooting Guide

Solutions to common installation, dependency, database, and runtime issues across Windows, Linux, and macOS.

---

## 1. Python Not Found or Wrong Version
- **Symptom:** `Python 3.10+ was not found` or `python: command not found`.
- **Fix (Windows):** Install Python 3.10+ from [python.org/downloads](https://www.python.org/downloads/) and check **"Add Python to PATH"**. Close and reopen Command Prompt.
- **Fix (Ubuntu/Debian):**
  ```bash
  sudo apt update && sudo apt install -y python3 python3-venv python3-pip
  ```
- **Fix (macOS):**
  ```bash
  brew install python@3.11
  ```

## 2. `ensurepip` / Virtual Environment Creation Fails on Linux
- **Symptom:** `The virtual environment was not created successfully because ensurepip is not available`.
- **Fix:** Install the distro venv package:
  ```bash
  sudo apt install -y python3-venv
  ```
  Then delete any partial `.venv` folder and rerun `./setup_linux_mac.sh`.

## 3. Permission Denied on `.sh` Scripts (Linux/macOS)
- **Symptom:** `bash: ./setup_linux_mac.sh: Permission denied`.
- **Fix:**
  ```bash
  chmod +x setup_linux_mac.sh run_linux_mac.sh
  ```

## 4. `ModuleNotFoundError` (e.g., `streamlit`, `pandas`, `sqlglot`, `plotly`, `pytest`)
- **Cause:** Running Python outside `.venv` or incomplete dependency installation.
- **Fix:**
  - Always launch via `run_windows.bat` / `run_linux_mac.sh`, or activate `.venv` first:
    - Windows: `.venv\Scripts\activate`
    - Linux/macOS: `source .venv/bin/activate`
  - Reinstall dependencies:
    ```bash
    pip install -r requirements.txt
    ```
  - Confirm with:
    ```bash
    python scripts/self_check.py
    ```

## 5. Offline Package Installation Fails
- **Cause:** `pip` needs internet access during initial setup.
- **Fix:** Connect to the internet once to run `setup_windows.bat` or `setup_linux_mac.sh`. After packages are installed inside `.venv`, TalkToData works completely offline.

## 6. CSV Upload Errors
- **Symptom:** `Unsupported file extension` → Ensure the file ends with `.csv` (export Excel `.xlsx` files as CSV first).
- **Symptom:** `Malformed CSV` → Verify consistent delimiters and balanced quotes.
- **Symptom:** `Could not decode as text` → Re-save the CSV with UTF-8 encoding.
- **Symptom:** `file is empty` → Ensure the CSV contains both a header row and at least one data row.

## 7. SQLite Locked or Corrupted Database
- **Symptom:** `sqlite3.OperationalError: database is locked` or stale tables.
- **Fix:**
  1. Stop any extra running Streamlit instances (`Ctrl+C`).
  2. Delete `data/talktodata.db`.
  3. Restart TalkToData — a fresh database will be created automatically.

## 8. Port 8501 Already in Use
- **Symptom:** Streamlit warns that port 8501 is occupied.
- **Fix:** Close the previous Streamlit window, or run on another port:
  ```bash
  streamlit run app.py --server.port 8502
  ```

## 9. Natural-Language Query Could Not Be Parsed
- **Cause:** Baseline V1 uses rule-based matching rather than an LLM.
- **Fix:**
  - Mention the exact column name shown in **View detected schema**.
  - For `INSERT`, use explicit `column=value` pairs (e.g., `Insert product='Desk', region='North', revenue=500`).
  - For `UPDATE`, use `Update column=new_value where id_column=value`.
  - For `DELETE`, always include a `WHERE` clause (e.g., `Delete record where orderid=1001`).

## 10. Tests Fail After Moving Project Between OSes
- **Cause:** Copying a `.venv` folder created on another OS (Windows binaries do not work on Linux, and vice versa).
- **Fix:** Delete the copied `.venv` and `data/*.db`, then rerun `setup_windows.bat` or `./setup_linux_mac.sh`.
