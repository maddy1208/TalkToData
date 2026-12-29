"""CSV parsing, validation, statistics, and dynamic SQLite ingestion."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Optional, Tuple, Union

import pandas as pd

from database.connection import DatabaseManager, quote_identifier, sanitize_identifier


MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB safety cap for local prototype
SUPPORTED_ENCODINGS = ("utf-8-sig", "utf-8", "latin-1", "cp1252")


@dataclass
class CSVLoadResult:
    """Summary returned after reading a CSV and loading it into SQLite."""

    table_name: str
    source_name: str
    row_count: int
    column_count: int
    columns: List[str]
    original_columns: Dict[str, str]
    column_types: Dict[str, str]
    missing_values: Dict[str, int]
    numeric_summary: Dict[str, Dict[str, Optional[float]]]
    preview_rows: List[Dict[str, Any]]
    warnings: List[str] = field(default_factory=list)


def _deduplicate_columns(raw_columns: List[str]) -> Tuple[List[str], Dict[str, str]]:
    """Sanitize CSV headers and ensure uniqueness (e.g. name, name_2)."""
    seen: Dict[str, int] = {}
    clean_cols: List[str] = []
    mapping: Dict[str, str] = {}

    for idx, original in enumerate(raw_columns):
        base = sanitize_identifier(str(original), fallback=f"col_{idx + 1}")
        count = seen.get(base, 0) + 1
        seen[base] = count
        unique_name = base if count == 1 else f"{base}_{count}"
        clean_cols.append(unique_name)
        mapping[unique_name] = str(original).strip() or unique_name

    return clean_cols, mapping


def infer_sqlite_type(series: pd.Series) -> str:
    """Infer an appropriate SQLite affinity (INTEGER, REAL, or TEXT) for a Series."""
    non_null = series.dropna()
    if non_null.empty:
        return "TEXT"

    if pd.api.types.is_bool_dtype(non_null):
        return "INTEGER"
    if pd.api.types.is_integer_dtype(non_null):
        return "INTEGER"
    if pd.api.types.is_float_dtype(non_null):
        # Treat floats that are all whole numbers (often caused by NaNs) as INTEGER
        try:
            if (non_null % 1 == 0).all():
                return "INTEGER"
        except TypeError:
            pass
        return "REAL"

    # Attempt numeric parsing on object/string columns
    str_vals = non_null.astype(str).str.strip()
    str_vals = str_vals[str_vals != ""]
    if str_vals.empty:
        return "TEXT"

    numeric_attempt = pd.to_numeric(str_vals, errors="coerce")
    if numeric_attempt.notna().all():
        if (numeric_attempt % 1 == 0).all():
            return "INTEGER"
        return "REAL"

    return "TEXT"


def _read_csv_bytes(raw_bytes: bytes, source_name: str) -> Tuple[pd.DataFrame, List[str]]:
    """Decode CSV bytes safely across common encodings and validate content."""
    if not raw_bytes or not raw_bytes.strip():
        raise ValueError(f"The file '{source_name}' is empty.")

    if len(raw_bytes) > MAX_FILE_SIZE_BYTES:
        raise ValueError(
            f"The file '{source_name}' exceeds the {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB limit."
        )

    warnings: List[str] = []
    last_error: Optional[Exception] = None

    for encoding in SUPPORTED_ENCODINGS:
        try:
            decoded = raw_bytes.decode(encoding)
            # Check for obvious binary content
            if "\x00" in decoded[:1024]:
                raise ValueError(f"The file '{source_name}' appears to be binary, not a CSV.")
            df = pd.read_csv(io.StringIO(decoded), sep=None, engine="python")
            if encoding not in ("utf-8", "utf-8-sig"):
                warnings.append(f"Decoded using fallback encoding '{encoding}'.")
            break
        except UnicodeDecodeError as exc:
            last_error = exc
        except pd.errors.EmptyDataError as exc:
            raise ValueError(f"The file '{source_name}' contains no readable CSV data.") from exc
        except pd.errors.ParserError as exc:
            raise ValueError(f"Malformed CSV in '{source_name}': {exc}") from exc
    else:
        raise ValueError(
            f"Could not decode '{source_name}' as text ({last_error})."
        )

    if df.empty or len(df.columns) == 0:
        raise ValueError(f"The file '{source_name}' has no data rows or columns.")

    # Drop completely empty rows created by trailing blank lines
    before_drop = len(df)
    df = df.dropna(how="all").reset_index(drop=True)
    dropped = before_drop - len(df)
    if dropped > 0:
        warnings.append(f"Skipped {dropped} completely empty row(s).")

    if df.empty:
        raise ValueError(f"The file '{source_name}' only contains empty rows.")

    return df, warnings


def _normalize_value_for_sqlite(val: Any, sqlite_type: str) -> Any:
    """Convert Pandas/NumPy scalar values to clean Python types for sqlite3."""
    if pd.isna(val):
        return None
    if sqlite_type == "INTEGER":
        if isinstance(val, bool):
            return int(val)
        return int(float(val))
    if sqlite_type == "REAL":
        return float(val)
    return str(val).strip()


def _build_numeric_summary(df: pd.DataFrame, col_types: Dict[str, str]) -> Dict[str, Dict[str, Optional[float]]]:
    """Compute count, mean, min, max, and sum for numeric columns."""
    summary: Dict[str, Dict[str, Optional[float]]] = {}
    for col, ctype in col_types.items():
        if ctype not in ("INTEGER", "REAL"):
            continue
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if series.empty:
            continue
        summary[col] = {
            "count": float(len(series)),
            "sum": round(float(series.sum()), 2),
            "mean": round(float(series.mean()), 2),
            "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
        }
    return summary


def load_dataframe_into_sqlite(
    df: pd.DataFrame,
    db: DatabaseManager,
    table_name: str,
    source_name: str = "dataframe",
    warnings: Optional[List[str]] = None,
) -> CSVLoadResult:
    """Normalize a DataFrame, create a typed SQLite table, and insert all rows."""
    if df.empty or len(df.columns) == 0:
        raise ValueError("Cannot load an empty dataset into SQLite.")

    clean_table = sanitize_identifier(Path(table_name).stem, fallback="dataset")
    clean_cols, original_mapping = _deduplicate_columns([str(c) for c in df.columns])

    work_df = df.copy()
    work_df.columns = clean_cols

    # Convert whitespace-only strings to missing values before type inference
    for col in clean_cols:
        if work_df[col].dtype == object:
            work_df[col] = work_df[col].map(
                lambda x: None if isinstance(x, str) and x.strip() == "" else x
            )

    col_types: Dict[str, str] = {col: infer_sqlite_type(work_df[col]) for col in clean_cols}
    missing_values: Dict[str, int] = {col: int(work_df[col].isna().sum()) for col in clean_cols}
    local_warnings = list(warnings or [])

    total_missing = sum(missing_values.values())
    if total_missing > 0:
        local_warnings.append(
            f"Detected {total_missing} missing value(s); stored as SQL NULL."
        )

    numeric_summary = _build_numeric_summary(work_df, col_types)

    # Create table atomically using inferred SQLite types
    col_defs = ", ".join(
        f"{quote_identifier(col)} {col_types[col]}" for col in clean_cols
    )
    placeholders = ", ".join("?" for _ in clean_cols)
    col_list_sql = ", ".join(quote_identifier(col) for col in clean_cols)

    records = [
        tuple(_normalize_value_for_sqlite(row[col], col_types[col]) for col in clean_cols)
        for _, row in work_df.iterrows()
    ]

    with db.connect() as conn:
        conn.execute(f"DROP TABLE IF EXISTS {quote_identifier(clean_table)};")
        conn.execute(f"CREATE TABLE {quote_identifier(clean_table)} ({col_defs});")
        conn.executemany(
            f"INSERT INTO {quote_identifier(clean_table)} ({col_list_sql}) VALUES ({placeholders});",
            records,
        )

    preview_df = work_df.head(10).where(pd.notna(work_df.head(10)), None)
    preview_rows = preview_df.to_dict(orient="records")

    return CSVLoadResult(
        table_name=clean_table,
        source_name=source_name,
        row_count=len(records),
        column_count=len(clean_cols),
        columns=clean_cols,
        original_columns=original_mapping,
        column_types=col_types,
        missing_values=missing_values,
        numeric_summary=numeric_summary,
        preview_rows=preview_rows,
        warnings=local_warnings,
    )


def load_csv(
    source: Union[str, Path, bytes, BinaryIO],
    db: DatabaseManager,
    table_name: Optional[str] = None,
    source_name: Optional[str] = None,
) -> CSVLoadResult:
    """Read a CSV from a file path, bytes, or uploaded stream and store it in SQLite."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"CSV file not found: {path}")
        if path.suffix.lower() != ".csv":
            raise ValueError(f"Unsupported file type '{path.suffix}'. Please provide a .csv file.")
        raw_bytes = path.read_bytes()
        inferred_name = source_name or path.name
        inferred_table = table_name or path.stem
    elif isinstance(source, bytes):
        raw_bytes = source
        inferred_name = source_name or "uploaded.csv"
        inferred_table = table_name or Path(inferred_name).stem
    else:
        raw_bytes = source.read()
        if isinstance(raw_bytes, str):
            raw_bytes = raw_bytes.encode("utf-8")
        stream_name = getattr(source, "name", "uploaded.csv")
        inferred_name = source_name or str(stream_name)
        inferred_table = table_name or Path(inferred_name).stem

    if Path(inferred_name).suffix and Path(inferred_name).suffix.lower() != ".csv":
        raise ValueError(
            f"Unsupported file extension for '{inferred_name}'. Please upload a .csv file."
        )

    df, warnings = _read_csv_bytes(raw_bytes, inferred_name)
    return load_dataframe_into_sqlite(
        df=df,
        db=db,
        table_name=inferred_table,
        source_name=inferred_name,
        warnings=warnings,
    )
