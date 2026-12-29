"""SQLite database connection management for TalkToData.

All paths are resolved via pathlib relative to the project root so the
application behaves identically on Windows, Linux, and macOS.
"""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DATA_DIR / "talktodata.db"

_IDENTIFIER_CLEAN_RE = re.compile(r"[^a-zA-Z0-9_]+")


def get_default_db_path() -> Path:
    """Return the default SQLite database path inside the project folder."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DEFAULT_DB_PATH


def sanitize_identifier(name: str, fallback: str = "table") -> str:
    """Convert an arbitrary filename or column header into a safe SQLite identifier."""
    cleaned = _IDENTIFIER_CLEAN_RE.sub("_", str(name).strip().lower()).strip("_")
    if not cleaned:
        cleaned = fallback
    if cleaned[0].isdigit():
        cleaned = f"t_{cleaned}"
    # Guard against SQLite reserved keywords by prefixing when needed
    reserved = {
        "select", "from", "where", "table", "order", "group", "insert",
        "update", "delete", "index", "create", "drop", "alter", "values",
        "limit", "join", "union", "all", "and", "or", "not", "null", "as",
    }
    if cleaned in reserved:
        cleaned = f"{cleaned}_col"
    return cleaned


def quote_identifier(identifier: str) -> str:
    """Safely double-quote a SQLite identifier after escaping embedded quotes."""
    escaped = str(identifier).replace('"', '""')
    return f'"{escaped}"'


class DatabaseManager:
    """Thin, safe wrapper around Python's built-in sqlite3 module."""

    def __init__(self, db_path: Optional[Path | str] = None) -> None:
        if db_path is None:
            self.db_path = get_default_db_path()
            self._is_memory = False
        elif str(db_path) == ":memory:":
            self.db_path = Path(":memory:")
            self._is_memory = True
        else:
            resolved = Path(db_path).expanduser().resolve()
            resolved.parent.mkdir(parents=True, exist_ok=True)
            self.db_path = resolved
            self._is_memory = False

        # Keep a persistent connection for in-memory DBs used by tests
        self._memory_conn: Optional[sqlite3.Connection] = None
        if self._is_memory:
            self._memory_conn = self._create_connection()
        else:
            # Enable WAL mode once per database file so consecutive reads/writes never stall
            init_conn = self._create_connection()
            try:
                init_conn.execute("PRAGMA journal_mode = WAL;")
            except sqlite3.OperationalError:
                pass
            finally:
                init_conn.close()

    def _create_connection(self) -> sqlite3.Connection:
        target = ":memory:" if self._is_memory else str(self.db_path)
        conn = sqlite3.connect(target, timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 15000;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection, committing on success and rolling back on error."""
        if self._is_memory:
            assert self._memory_conn is not None
            try:
                yield self._memory_conn
                self._memory_conn.commit()
            except Exception:
                self._memory_conn.rollback()
                raise
            return

        conn = self._create_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def list_tables(self) -> List[str]:
        """Return all user-created tables sorted alphabetically."""
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
                "ORDER BY name;"
            ).fetchall()
        return [str(row["name"]) for row in rows]

    def table_exists(self, table_name: str) -> bool:
        """Check whether a table exists in the current SQLite database."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?;",
                (table_name,),
            ).fetchone()
        return row is not None

    def get_row_count(self, table_name: str) -> int:
        """Return exact row count for an existing table."""
        if not self.table_exists(table_name):
            raise ValueError(f"Table '{table_name}' does not exist.")
        with self.connect() as conn:
            row = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM {quote_identifier(table_name)};"
            ).fetchone()
        return int(row["cnt"]) if row else 0

    def drop_table(self, table_name: str) -> None:
        """Internal helper used only when replacing a dataset or cleaning up tests."""
        if not self.table_exists(table_name):
            return
        with self.connect() as conn:
            conn.execute(f"DROP TABLE IF EXISTS {quote_identifier(table_name)};")

    def close(self) -> None:
        """Close the persistent in-memory connection if open."""
        if self._memory_conn is not None:
            self._memory_conn.close()
            self._memory_conn = None
