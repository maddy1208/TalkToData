<<<<<<< HEAD

# TalkToData — Basic Working Prototype (V1)

**TalkToData** is an offline-capable, cross-platform natural-language data analytics prototype built with **Python 3.10+**, **Streamlit**, **Pandas**, **SQLite**, **SQLGlot**, **Plotly**, and **Pytest**.

Upload any CSV dataset, ask questions in plain English, inspect the generated SQL query, confirm any data modifications safely, and view results with interactive charts.

> **Scope Notice:** This Basic V1 prototype uses a **deterministic rule-based Text-to-SQL engine**. Advanced research components from the original project proposal — **LLM fine-tuning with LoRA (Llama 3 / Mistral)**, **RAG schema retrieval**, **ChromaDB / FAISS**, and **Spider / WikiSQL benchmark evaluation** — are **NOT yet implemented**. Abstract interfaces for future integration are provided in `modules/future_interfaces.py`.

---

## Prerequisites

Python **3.10 or newer** is the only major prerequisite.

- **Windows:** Download from [python.org/downloads](https://www.python.org/downloads/). During installation, check **"Add Python to PATH"**.
- **Ubuntu / Debian Linux:**
  ```bash
  sudo apt update && sudo apt install -y python3 python3-venv python3-pip
  ```
- **macOS (Homebrew):**
  ```bash
  brew install python@3.11
  ```

No paid APIs, API keys, Docker, PostgreSQL, or MySQL servers are required. After dependencies are installed once, the application works **completely offline**.

---

## Quick Start

### Universal (Windows, Linux & macOS — Recommended)

```bash
python3 setup_and_run.py        # Linux / macOS
py setup_and_run.py             # Windows
```

Useful flags: `--setup-only`, `--run-only`, `--test-only`, `--build-zip`, `--port 8502`, `--offline-dir wheelhouse`. See [`docs/SETUP_AND_RUN_GUIDE.md`](docs/SETUP_AND_RUN_GUIDE.md) for the complete cross-platform & offline guide.

### Windows (Batch Scripts)

1. Double-click **`setup_windows.bat`** (creates `.venv`, installs packages, runs self-checks and tests, launches Streamlit).
2. Next time, double-click **`run_windows.bat`**.

### Linux / macOS (Shell Scripts)

1. Make scripts executable once:
   ```bash
   chmod +x setup_linux_mac.sh run_linux_mac.sh
   ```
2. Run initial setup:
   ```bash
   ./setup_linux_mac.sh
   ```
3. Next time, run:
   ```bash
   ./run_linux_mac.sh
   ```

---

## Running Tests & Self-Checks

```bash
python scripts/self_check.py
python scripts/run_tests.py
```

`run_tests.py` runs the full Pytest suite, prints clear PASS/FAIL results, and returns a nonzero exit code if any test fails.

---

## Supported Natural-Language Queries

| Category            | Examples                                                              |
| ------------------- | --------------------------------------------------------------------- |
| Read / Select       | `Show all employees.` · `List all records`                            |
| Aggregates          | `Find average salary.` · `Total revenue` · `How many rows are there?` |
| Grouped Analytics   | `Show total revenue by region.` · `Average salary by department`      |
| Top-N / Ordering    | `Find the top 5 products.` · `Bottom 3 salary`                        |
| Filtering (`WHERE`) | `Show employees earning above 50000.` · `Records in North`            |
| Insert (Confirmed)  | `Insert product='Chair', region='North', revenue=350`                 |
| Update (Confirmed)  | `Update salary=75000 where name='Bob'`                                |
| Delete (Confirmed)  | `Delete record where employeeid=2`                                    |

All `INSERT`, `UPDATE`, and `DELETE` queries use parameterized SQLite bindings, show affected records before execution, and **require explicit user confirmation**.

---

## Project Structure

```text
TalkToData/
├── app.py                        # Streamlit web interface
├── database/
│   └── connection.py             # Portable SQLite connection manager
├── modules/
│   ├── csv_handler.py            # CSV parsing, type detection, stats, ingestion
│   ├── schema_extractor.py       # Dynamic SQLite schema introspection
│   ├── text_to_sql.py            # Rule-based Text-to-SQL engine
│   ├── sql_validator.py          # SQLGlot AST safety & schema validation
│   ├── query_executor.py         # Controlled execution & confirmation gate
│   ├── result_visualizer.py      # Automatic Plotly chart builder
│   └── future_interfaces.py      # Phase-2 interfaces (LLM, LoRA, RAG, benchmarks)
├── tests/                        # Sample CSVs & automated Pytest suite
├── scripts/                      # self_check.py & run_tests.py
├── docs/                         # Full academic & viva documentation
├── requirements.txt
├── setup_windows.bat / run_windows.bat
└── setup_linux_mac.sh / run_linux_mac.sh
```

---

## Documentation Index

- `docs/COMPLETE_APP_AND_DEPLOY_GUIDE.md` — Everything explained (frontend, backend, SQL generation, safety) + free deployment guide
- `docs/PROJECT_DOCUMENTATION.md` — Complete academic project report
- `docs/IMPLEMENTATION_DETAILS.md` — Module-by-module engineering guide
- `docs/ORIGINAL_PROPOSED_ARCHITECTURE.md` — Original PPT architecture (LLM, LoRA, RAG, Spider/WikiSQL)
- `docs/CURRENT_VS_FUTURE_IMPLEMENTATION.md` — Baseline vs. planned Phase 2 comparison
- `docs/VIVA_QUESTIONS.md` — 45 technical & project viva Q&As
- `docs/DEMONSTRATION_GUIDE.md` — 3–5 minute live demo script
- # `docs/TROUBLESHOOTING.md` — Common errors and fixes

# TalkToData

v1 of TalkToData a deterministic rule-based Text-to-SQL engine.

> > > > > > > 2859e3d8c4571a0f8c036203fc0a01e35d8d160c
