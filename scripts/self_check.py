"""Environment and project integrity self-check for TalkToData."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REQUIRED_FILES = [
    "app.py",
    "requirements.txt",
    "database/connection.py",
    "modules/csv_handler.py",
    "modules/schema_extractor.py",
    "modules/text_to_sql.py",
    "modules/sql_validator.py",
    "modules/query_executor.py",
    "modules/result_visualizer.py",
    "modules/future_interfaces.py",
    "tests/sample_sales.csv",
    "tests/sample_employees.csv",
]
REQUIRED_PACKAGES = ["streamlit", "pandas", "plotly", "sqlglot", "pytest", "sqlite3"]


def main() -> int:
    print("TalkToData Self-Check")
    print("=" * 40)
    failures = 0

    # 1. Python version check
    ver = sys.version_info
    if ver >= (3, 10):
        print(f"[PASS] Python {ver.major}.{ver.minor}.{ver.micro}")
    else:
        print(f"[FAIL] Python 3.10+ required (found {ver.major}.{ver.minor}.{ver.micro})")
        failures += 1

    # 2. Required files check
    for rel in REQUIRED_FILES:
        path = PROJECT_ROOT / rel
        if path.exists():
            print(f"[PASS] File present: {rel}")
        else:
            print(f"[FAIL] Missing file: {rel}")
            failures += 1

    # 3. Required Python dependencies check
    for pkg in REQUIRED_PACKAGES:
        try:
            importlib.import_module(pkg)
            print(f"[PASS] Package importable: {pkg}")
        except Exception as exc:
            print(f"[FAIL] Package missing ({pkg}): {exc}")
            failures += 1

    print("=" * 40)
    if failures:
        print(f"Self-check finished with {failures} failure(s).")
        print("Install missing dependencies with: pip install -r requirements.txt")
        return 1

    print("All self-checks PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
