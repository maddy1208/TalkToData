"""Platform-independent setup, verification, and launcher for TalkToData.

Works identically on Windows, Linux (Ubuntu/Debian/Fedora/Arch), and macOS
using only Python's standard library.

Usage:
    python setup_and_run.py                 # Full setup + self-check + tests + launch
    python setup_and_run.py --setup-only    # Install dependencies, self-check & tests only
    python setup_and_run.py --run-only      # Reuse .venv and launch Streamlit
    python setup_and_run.py --test-only     # Reuse .venv and run self-check + Pytest
    python setup_and_run.py --build-zip     # Package a clean TalkToData_Basic_V1.zip
    python setup_and_run.py --port 8502     # Launch Streamlit on a custom port
    python setup_and_run.py --offline-dir wheelhouse  # Install offline from local wheels
"""

from __future__ import annotations

import argparse
import os
import platform
import stat
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
VENV_DIR = PROJECT_ROOT / ".venv"
REQUIREMENTS_FILE = PROJECT_ROOT / "requirements.txt"
SELF_CHECK_SCRIPT = PROJECT_ROOT / "scripts" / "self_check.py"
RUN_TESTS_SCRIPT = PROJECT_ROOT / "scripts" / "run_tests.py"
APP_FILE = PROJECT_ROOT / "app.py"


def get_venv_python() -> Path:
    """Return the platform-specific Python executable inside .venv."""
    if platform.system() == "Windows":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def ensure_python_version() -> None:
    if sys.version_info < (3, 10):
        print(
            f"[ERROR] Python 3.10 or newer is required (detected "
            f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro})."
        )
        sys.exit(1)
    print(f"[OK] Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} ({platform.system()})")


def ensure_venv() -> Path:
    venv_py = get_venv_python()
    if venv_py.exists():
        print(f"[1/4] Reusing existing virtual environment: {VENV_DIR}")
        return venv_py

    print(f"[1/4] Creating virtual environment: {VENV_DIR}")
    try:
        builder = venv.EnvBuilder(with_pip=True, clear=False)
        builder.create(str(VENV_DIR))
    except Exception as exc:
        print(f"[ERROR] Could not create virtual environment: {exc}")
        if platform.system() == "Linux":
            print("Tip (Ubuntu/Debian): sudo apt update && sudo apt install -y python3-venv python3-pip")
        sys.exit(1)

    if not venv_py.exists():
        print(f"[ERROR] Virtual environment Python not found at {venv_py}")
        sys.exit(1)
    return venv_py


def run_step(cmd: list[str], label: str) -> None:
    print(label)
    proc = subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=False)
    if proc.returncode != 0:
        print(f"[ERROR] Command failed with exit code {proc.returncode}: {' '.join(cmd)}")
        sys.exit(proc.returncode)


def install_dependencies(venv_py: Path, offline_dir: str | None = None) -> None:
    if not REQUIREMENTS_FILE.exists():
        print(f"[ERROR] Missing {REQUIREMENTS_FILE}")
        sys.exit(1)

    if offline_dir:
        wheel_path = Path(offline_dir).expanduser().resolve()
        if not wheel_path.exists():
            print(f"[ERROR] Offline wheel directory not found: {wheel_path}")
            sys.exit(1)
        run_step(
            [
                str(venv_py), "-m", "pip", "install", "--no-index",
                f"--find-links={wheel_path}", "-r", str(REQUIREMENTS_FILE),
            ],
            f"[2/4] Installing dependencies OFFLINE from {wheel_path}...",
        )
    else:
        run_step(
            [str(venv_py), "-m", "pip", "install", "--upgrade", "pip"],
            "[2/4] Upgrading pip inside .venv...",
        )
        run_step(
            [str(venv_py), "-m", "pip", "install", "-r", str(REQUIREMENTS_FILE)],
            "[2/4] Installing dependencies from requirements.txt...",
        )


def build_distribution_zip() -> None:
    out_zip = PROJECT_ROOT.parent / "TalkToData_Basic_V1.zip"
    exclude_dirs = {".venv", "venv", "__pycache__", ".pytest_cache", "data", "wheelhouse", ".git"}
    exclude_exts = {".pyc", ".pyo", ".db", ".sqlite", ".sqlite3", ".zip"}

    count = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(PROJECT_ROOT.rglob("*")):
            rel = path.relative_to(PROJECT_ROOT)
            if any(part in exclude_dirs for part in rel.parts) or path.is_dir():
                continue
            if path.suffix.lower() in exclude_exts:
                continue
            arcname = f"{PROJECT_ROOT.name}/{rel.as_posix()}"
            zinfo = zipfile.ZipInfo.from_file(path, arcname)
            mode = 0o755 if path.suffix == ".sh" else 0o644
            zinfo.external_attr = (stat.S_IFREG | mode) << 16
            zinfo.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zinfo, path.read_bytes())
            count += 1

    print(f"[OK] Packaged {count} clean files into: {out_zip} ({out_zip.stat().st_size} bytes)")


def launch_streamlit(venv_py: Path, port: int) -> None:
    cmd = [
        str(venv_py), "-m", "streamlit", "run", str(APP_FILE),
        "--server.port", str(port),
    ]
    print(f"\nLaunching TalkToData at http://localhost:{port} (Press Ctrl+C to stop)...")
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    raise SystemExit(subprocess.call(cmd, cwd=str(PROJECT_ROOT), env=env))


def main() -> int:
    parser = argparse.ArgumentParser(description="Platform-independent TalkToData setup & launcher")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--setup-only", action="store_true", help="Create .venv, install packages, run checks & tests")
    group.add_argument("--run-only", action="store_true", help="Skip setup and launch Streamlit using existing .venv")
    group.add_argument("--test-only", action="store_true", help="Run self-check and Pytest using existing .venv")
    group.add_argument("--build-zip", action="store_true", help="Create a clean portable ZIP without .venv or caches")
    parser.add_argument("--port", type=int, default=8501, help="Streamlit port (default: 8501)")
    parser.add_argument("--offline-dir", type=str, default=None, help="Install packages offline from a local wheelhouse folder")
    args = parser.parse_args()

    ensure_python_version()

    if args.build_zip:
        build_distribution_zip()
        return 0

    venv_py = get_venv_python()
    if args.run_only:
        if not venv_py.exists():
            print("[ERROR] Virtual environment not found. Run: python setup_and_run.py")
            return 1
        launch_streamlit(venv_py, args.port)
        return 0

    if args.test_only:
        if not venv_py.exists():
            print("[ERROR] Virtual environment not found. Run: python setup_and_run.py --setup-only")
            return 1
        run_step([str(venv_py), str(SELF_CHECK_SCRIPT)], "[1/2] Running self-checks...")
        run_step([str(venv_py), str(RUN_TESTS_SCRIPT)], "[2/2] Running automated tests...")
        return 0

    venv_py = ensure_venv()
    install_dependencies(venv_py, offline_dir=args.offline_dir)
    run_step([str(venv_py), str(SELF_CHECK_SCRIPT)], "[3/4] Running self-checks...")
    run_step([str(venv_py), str(RUN_TESTS_SCRIPT)], "[4/4] Running automated tests...")

    if args.setup_only:
        print("\n[DONE] Setup complete. Start the app anytime with:")
        print(f"  {sys.executable} setup_and_run.py --run-only")
        return 0

    launch_streamlit(venv_py, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
