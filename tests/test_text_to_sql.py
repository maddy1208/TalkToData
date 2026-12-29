"""Automated tests for the rule-based Text-to-SQL converter."""

from __future__ import annotations

from database.connection import DatabaseManager
from modules.csv_handler import load_csv
from modules.schema_extractor import extract_table_schema
from modules.text_to_sql import TextToSQLConverter


def _build_employees_schema():
    db = DatabaseManager(":memory:")
    csv_bytes = (
        b"EmployeeID,Name,Department,Salary\n"
        b"1,Alice,Engineering,82000\n"
        b"2,Bob,Sales,48000\n"
        b"3,Carol,Engineering,95000\n"
    )
    load_csv(csv_bytes, db=db, table_name="employees", source_name="employees.csv")
    return db, extract_table_schema(db, "employees")


def _build_sales_schema():
    db = DatabaseManager(":memory:")
    csv_bytes = (
        b"OrderID,Product,Region,Revenue,Quantity\n"
        b"1001,Laptop,North,1200,2\n"
        b"1002,Phone,South,800,3\n"
        b"1003,Tablet,East,450,2\n"
    )
    load_csv(csv_bytes, db=db, table_name="sales", source_name="sales.csv")
    return db, extract_table_schema(db, "sales")


def test_select_all_and_average() -> None:
    db, schema = _build_employees_schema()
    conv = TextToSQLConverter()

    q1 = conv.generate("Show all employees.", schema)
    assert q1.ok
    assert q1.operation == "SELECT"
    assert 'FROM "employees"' in q1.sql

    q2 = conv.generate("Find average salary.", schema)
    assert q2.ok
    assert "AVG(" in q2.sql.upper()
    assert '"salary"' in q2.sql.lower()
    db.close()


def test_group_by_and_top_n() -> None:
    db, schema = _build_sales_schema()
    conv = TextToSQLConverter()

    q_grp = conv.generate("Show total revenue by region.", schema)
    assert q_grp.ok
    assert "GROUP BY" in q_grp.sql.upper()
    assert "SUM(" in q_grp.sql.upper()
    assert "region" in q_grp.sql.lower()

    q_top = conv.generate("Find the top 5 products.", schema)
    assert q_top.ok
    assert "LIMIT 5" in q_top.sql.upper()
    assert "ORDER BY" in q_top.sql.upper()
    db.close()


def test_where_condition_parameterized() -> None:
    db, schema = _build_employees_schema()
    conv = TextToSQLConverter()

    q = conv.generate("Show employees earning above 50000.", schema)
    assert q.ok
    assert "WHERE" in q.sql.upper()
    assert "?" in q.sql
    assert 50000 in q.params
    db.close()


def test_insert_update_delete_generation() -> None:
    db, schema = _build_employees_schema()
    conv = TextToSQLConverter()

    q_ins = conv.generate(
        "Insert employeeid=4, name='David', department='HR', salary=55000", schema
    )
    assert q_ins.ok
    assert q_ins.operation == "INSERT"
    assert q_ins.requires_confirmation is True
    assert q_ins.params == (4, "David", "HR", 55000)

    q_upd = conv.generate("Update salary=75000 where name='Bob'", schema)
    assert q_upd.ok
    assert q_upd.operation == "UPDATE"
    assert q_upd.requires_confirmation is True
    assert q_upd.preview_where_sql is not None
    assert 75000 in q_upd.params

    q_del = conv.generate("Delete record where employeeid=2", schema)
    assert q_del.ok
    assert q_del.operation == "DELETE"
    assert q_del.requires_confirmation is True
    assert q_del.preview_where_sql is not None
    assert q_del.params == (2,)
    db.close()


def test_invalid_delete_and_insert_handled_gracefully() -> None:
    db, schema = _build_employees_schema()
    conv = TextToSQLConverter()

    q_del = conv.generate("Delete everything", schema)
    assert not q_del.ok
    assert "WHERE" in (q_del.error or "")

    q_ins = conv.generate("Insert unknown_col=123", schema)
    assert not q_ins.ok
    assert "Unknown column" in (q_ins.error or "")
    db.close()
