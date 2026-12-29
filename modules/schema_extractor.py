"""SQLite schema extraction and metadata formatting for TalkToData."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from database.connection import DatabaseManager, quote_identifier


@dataclass
class ColumnInfo:
    """Metadata describing a single SQLite column."""

    name: str
    data_type: str
    not_null: bool = False
    is_primary_key: bool = False
    null_count: int = 0
    distinct_count: int = 0
    sample_values: List[Any] = field(default_factory=list)

    @property
    def is_numeric(self) -> bool:
        upper = self.data_type.upper()
        return any(tok in upper for tok in ("INT", "REAL", "FLOA", "DOUB", "NUM", "DEC"))


@dataclass
class TableSchema:
    """Complete schema metadata for one SQLite table."""

    table_name: str
    row_count: int
    columns: List[ColumnInfo]

    @property
    def column_names(self) -> List[str]:
        return [c.name for c in self.columns]

    @property
    def numeric_columns(self) -> List[str]:
        return [c.name for c in self.columns if c.is_numeric]

    @property
    def text_columns(self) -> List[str]:
        return [c.name for c in self.columns if not c.is_numeric]

    def get_column(self, name: str) -> ColumnInfo | None:
        target = name.lower()
        for col in self.columns:
            if col.name.lower() == target:
                return col
        return None

    def to_prompt_text(self) -> str:
        """Render a compact schema summary useful for future LLM/RAG integration."""
        cols = ", ".join(f"{c.name} ({c.data_type})" for c in self.columns)
        return f"Table {self.table_name} [{self.row_count} rows]: {cols}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "table_name": self.table_name,
            "row_count": self.row_count,
            "columns": [
                {
                    "name": c.name,
                    "data_type": c.data_type,
                    "not_null": c.not_null,
                    "is_primary_key": c.is_primary_key,
                    "null_count": c.null_count,
                    "distinct_count": c.distinct_count,
                    "sample_values": c.sample_values,
                    "is_numeric": c.is_numeric,
                }
                for c in self.columns
            ],
        }


def extract_table_schema(db: DatabaseManager, table_name: str, sample_limit: int = 5) -> TableSchema:
    """Inspect a SQLite table using PRAGMA table_info and lightweight stats queries."""
    if not db.table_exists(table_name):
        raise ValueError(f"Table '{table_name}' does not exist.")

    quoted_table = quote_identifier(table_name)
    columns: List[ColumnInfo] = []

    with db.connect() as conn:
        row_count_row = conn.execute(f"SELECT COUNT(*) AS cnt FROM {quoted_table};").fetchone()
        row_count = int(row_count_row["cnt"]) if row_count_row else 0

        pragma_rows = conn.execute(f"PRAGMA table_info({quoted_table});").fetchall()
        for row in pragma_rows:
            col_name = str(row["name"])
            quoted_col = quote_identifier(col_name)
            data_type = str(row["type"] or "TEXT").upper()

            null_row = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM {quoted_table} WHERE {quoted_col} IS NULL;"
            ).fetchone()
            distinct_row = conn.execute(
                f"SELECT COUNT(DISTINCT {quoted_col}) AS cnt FROM {quoted_table};"
            ).fetchone()
            sample_rows = conn.execute(
                f"SELECT DISTINCT {quoted_col} AS val FROM {quoted_table} "
                f"WHERE {quoted_col} IS NOT NULL LIMIT ?;",
                (sample_limit,),
            ).fetchall()

            columns.append(
                ColumnInfo(
                    name=col_name,
                    data_type=data_type,
                    not_null=bool(row["notnull"]),
                    is_primary_key=bool(row["pk"]),
                    null_count=int(null_row["cnt"]) if null_row else 0,
                    distinct_count=int(distinct_row["cnt"]) if distinct_row else 0,
                    sample_values=[sr["val"] for sr in sample_rows],
                )
            )

    return TableSchema(table_name=table_name, row_count=row_count, columns=columns)


def extract_database_schema(db: DatabaseManager) -> Dict[str, TableSchema]:
    """Return schemas for all user tables inside the SQLite database."""
    return {name: extract_table_schema(db, name) for name in db.list_tables()}
