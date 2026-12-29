"""Single-command automated test runner for TalkToData.

Usage:
    python scripts/run_tests.py

Displays clear PASS/FAIL results and returns a nonzero exit code on failure.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    print("Running TalkToData automated test suite (Pytest)...")
    print("-" * 55)

    cmd = [sys.executable, "-m", "pytest", str(PROJECT_ROOT / "tests"), "-v", "--tb=short"]
    try:
        proc = subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=False)
    except FileNotFoundError:
        print("[FAIL] Could not invoke Python interpreter.")
        return 1

    print("-" * 55)
    if proc.returncode == 0:
        print("RESULT: PASS — All TalkToData tests succeeded.")
    else:
        print(f"RESULT: FAIL — Pytest exited with code {proc.returncode}.")
        if proc.returncode == 1:
            print("Review the failing assertions above and fix before deploying.")
        else:
            print("Ensure pytest and dependencies are installed: pip install -r requirements.txt")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
