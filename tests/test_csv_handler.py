"""Automated tests for CSV parsing, type inference, and SQLite ingestion."""

from __future__ import annotations

import pandas as pd
import pytest

from database.connection import DatabaseManager
from modules.csv_handler import infer_sqlite_type, load_csv
from modules.schema_extractor import extract_table_schema


def test_infer_sqlite_types() -> None:
    assert infer_sqlite_type(pd.Series([1, 2, 3])) == "INTEGER"
    assert infer_sqlite_type(pd.Series([1.5, 2.25, 3.0])) == "REAL"
    assert infer_sqlite_type(pd.Series(["North", "South", "East"])) == "TEXT"
    assert infer_sqlite_type(pd.Series([10.0, None, 20.0])) == "INTEGER"
    assert infer_sqlite_type(pd.Series(["100", "250", "300"])) == "INTEGER"
    assert infer_sqlite_type(pd.Series(["", None])) == "TEXT"


def test_load_sample_sales_csv(tmp_path) -> None:
    db = DatabaseManager(":memory:")
    csv_bytes = (
        b"OrderID,Product,Region,Revenue,Profit,Quantity\n"
        b"1001,Laptop,North,1200,220,2\n"
        b"1002,Phone,South,800.5,140.25,3\n"
    )
    res = load_csv(csv_bytes, db=db, table_name="sales_test", source_name="sales_test.csv")

    assert res.table_name == "sales_test"
    assert res.row_count == 2
    assert res.column_count == 6
    assert res.column_types["orderid"] == "INTEGER"
    assert res.column_types["product"] == "TEXT"
    assert res.column_types["revenue"] == "REAL"
    assert "revenue" in res.numeric_summary
    assert res.numeric_summary["revenue"]["sum"] == pytest.approx(2000.5)

    schema = extract_table_schema(db, "sales_test")
    assert schema.row_count == 2
    assert "product" in schema.text_columns
    assert "revenue" in schema.numeric_columns
    db.close()


def test_missing_values_and_duplicate_headers() -> None:
    db = DatabaseManager(":memory:")
    # Exact duplicates: Pandas renames the second 'Name' to 'Name.1', sanitized to 'name_1'
    csv_bytes = b"Name,Name,Score\nAlice,A,95\nBob,,\n"
    res = load_csv(csv_bytes, db=db, table_name="dups", source_name="dups.csv")

    assert res.columns == ["name", "name_1", "score"]
    assert res.missing_values["name_1"] == 1
    assert res.missing_values["score"] == 1
    assert any("missing value" in w.lower() for w in res.warnings)

    # Case-insensitive duplicates: handled by _deduplicate_columns() as 'name_2'
    csv_ci = b"Name,name,Score\nAlice,A,95\n"
    res_ci = load_csv(csv_ci, db=db, table_name="dups_ci", source_name="dups_ci.csv")
    assert res_ci.columns == ["name", "name_2", "score"]
    db.close()


def test_rejects_empty_and_non_csv_files() -> None:
    db = DatabaseManager(":memory:")
    with pytest.raises(ValueError, match="empty"):
        load_csv(b"   \n  ", db=db, source_name="empty.csv")
    with pytest.raises(ValueError, match="Unsupported file extension"):
        load_csv(b"a,b\n1,2\n", db=db, source_name="notes.txt")
    db.close()
