# TalkToData — Complete Cross-Platform Setup, Build & Run Guide

This guide covers **Windows**, **Linux (Ubuntu / Debian / Fedora / Arch)**, and **macOS** using one universal script (`setup_and_run.py`) plus optional native OS scripts.

---

## 1. Prerequisite: Install Python 3.10+

### Windows
1. Download Python 3.11 or 3.12 from [python.org/downloads](https://www.python.org/downloads/).
2. **Important:** Check **"Add python.exe to PATH"** on the first installer screen.
3. Verify in Command Prompt or PowerShell:
   ```bat
   py --version
   ```

### Ubuntu / Debian Linux
```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
python3 --version
```

### Fedora / RHEL
```bash
sudo dnf install -y python3 python3-pip
python3 --version
```

### macOS
```bash
brew install python@3.11
python3 --version
```

---

## 2. Universal One-Command Setup & Run (All Operating Systems)

Open a terminal inside the extracted `TalkToData/` folder and run:

### Windows
```bat
py setup_and_run.py
```

### Linux / macOS
```bash
python3 setup_and_run.py
```

This single script automatically:
1. Verifies Python 3.10+ is installed.
2. Creates an isolated `.venv` virtual environment (or reuses it if present).
3. Installs all required packages from `requirements.txt`.
4. Runs `scripts/self_check.py` (files, Python version, imports).
5. Runs `scripts/run_tests.py` (full Pytest suite).
6. Launches the TalkToData Streamlit app at **`http://localhost:8501`**.

---

## 3. Useful Universal Script Modes

Replace `python3` with `py` on Windows.

| Task | Command |
| --- | --- |
| Full setup + tests + launch | `python3 setup_and_run.py` |
| Install & test only (no launch) | `python3 setup_and_run.py --setup-only` |
| Run app (reuse existing `.venv`) | `python3 setup_and_run.py --run-only` |
| Run on a custom port (e.g. 8502) | `python3 setup_and_run.py --run-only --port 8502` |
| Run self-check + Pytest only | `python3 setup_and_run.py --test-only` |
| Build clean portable ZIP archive | `python3 setup_and_run.py --build-zip` |
| Install completely offline from wheels | `python3 setup_and_run.py --offline-dir wheelhouse` |

---

## 4. Optional OS-Specific Launcher Scripts

- **Windows:**
  - First time: double-click `setup_windows.bat`
  - Subsequent runs: double-click `run_windows.bat`
- **Linux / macOS:**
  - Grant execute permission once:
    ```bash
    chmod +x setup_linux_mac.sh run_linux_mac.sh
    ```
  - First time: `./setup_linux_mac.sh`
  - Subsequent runs: `./run_linux_mac.sh`

---

## 5. Offline Setup (Transferring to a Machine Without Internet)

On an internet-connected computer with the same OS/Python version:
```bash
python3 -m pip download -r requirements.txt -d wheelhouse
```
Copy `TalkToData/` (including `wheelhouse/`) to the offline machine, then run:
```bash
python3 setup_and_run.py --offline-dir wheelhouse
```
After installation finishes once, TalkToData runs completely offline with zero API keys or external servers.

---

## 6. Manual Setup (If You Prefer Explicit Commands)

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python scripts/self_check.py
python scripts/run_tests.py
streamlit run app.py
```

### Windows (Command Prompt)
```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts\self_check.py
python scripts\run_tests.py
streamlit run app.py
```

---

## 7. Building / Moving the Project Between OSes

Never copy `.venv` or `data/*.db` across Windows, Linux, and macOS. Run:
```bash
python3 setup_and_run.py --build-zip
```
This outputs a clean **`TalkToData_Basic_V1.zip`** one folder above `TalkToData/`, excluding `.venv`, `__pycache__`, `.pytest_cache`, and runtime SQLite databases. Extract it on the target OS and run `python3 setup_and_run.py` (or `py setup_and_run.py` on Windows).

---

## 8. Test Datasets Included

Once the app opens in your browser, upload any CSV from `TalkToData/dummy/dataset/`:
- `sales_orders.csv` (30 rows)
- `employees.csv` (25 rows)
- `retail_inventory.csv` (20 rows)
- `student_grades.csv` (20 rows)
