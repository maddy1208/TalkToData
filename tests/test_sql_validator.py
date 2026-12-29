"""Automated tests for SQLGlot AST-based SQL validation."""

from __future__ import annotations

from database.connection import DatabaseManager
from modules.csv_handler import load_csv
from modules.schema_extractor import extract_database_schema
from modules.sql_validator import SQLValidator


def _sample_schema():
    db = DatabaseManager(":memory:")
    load_csv(
        b"OrderID,Product,Revenue\n1,Laptop,1200\n",
        db=db,
        table_name="sales",
        source_name="sales.csv",
    )
    schema = extract_database_schema(db)
    return db, schema


def test_allows_valid_crud_statements() -> None:
    db, schema = _sample_schema()
    validator = SQLValidator()

    sel = validator.validate('SELECT * FROM "sales" WHERE "revenue" > ?;', params=(500,), schema=schema)
    assert sel.is_valid
    assert sel.operation == "SELECT"
    assert not sel.requires_confirmation

    ins = validator.validate(
        'INSERT INTO "sales" ("orderid", "product", "revenue") VALUES (?, ?, ?);',
        params=(2, "Phone", 700),
        schema=schema,
    )
    assert ins.is_valid
    assert ins.operation == "INSERT"
    assert ins.requires_confirmation

    upd = validator.validate(
        'UPDATE "sales" SET "revenue" = ? WHERE "orderid" = ?;',
        params=(1500, 1),
        schema=schema,
    )
    assert upd.is_valid
    assert upd.requires_confirmation
    assert upd.has_where_clause

    dele = validator.validate(
        'DELETE FROM "sales" WHERE "orderid" = ?;',
        params=(1,),
        schema=schema,
    )
    assert dele.is_valid
    assert dele.requires_confirmation
    db.close()


def test_blocks_unsafe_and_multiple_statements() -> None:
    db, schema = _sample_schema()
    validator = SQLValidator()

    assert not validator.validate("DROP TABLE sales;", schema=schema).is_valid
    assert not validator.validate("ALTER TABLE sales ADD COLUMN x INT;", schema=schema).is_valid
    assert not validator.validate("CREATE TABLE evil (a INT);", schema=schema).is_valid
    assert not validator.validate("PRAGMA table_info(sales);", schema=schema).is_valid
    assert not validator.validate(
        "SELECT * FROM sales; DROP TABLE sales;", schema=schema
    ).is_valid
    assert not validator.validate(
        "SELECT * FROM sqlite_master;", schema=schema
    ).is_valid
    assert not validator.validate(
        "SELECT load_extension('evil');", schema=schema
    ).is_valid
    db.close()


def test_validates_schema_and_parameter_counts() -> None:
    db, schema = _sample_schema()
    validator = SQLValidator()

    assert not validator.validate("SELECT * FROM nonexistent;", schema=schema).is_valid
    assert not validator.validate('SELECT "fake_col" FROM "sales";', schema=schema).is_valid
    assert not validator.validate(
        'SELECT * FROM "sales" WHERE "revenue" > ?;', params=(100, 200), schema=schema
    ).is_valid

    # UPDATE without WHERE is flagged with a warning
    upd_all = validator.validate('UPDATE "sales" SET "revenue" = ?;', params=(0,), schema=schema)
    assert upd_all.is_valid
    assert not upd_all.has_where_clause
    assert any("NO WHERE clause" in w for w in upd_all.warnings)
    db.close()
