"""End-to-end integration tests: CSV -> SQLite -> Text-to-SQL -> Validator -> Results."""

from __future__ import annotations

from pathlib import Path

import pytest

from database.connection import DatabaseManager
from modules.csv_handler import load_csv
from modules.query_executor import QueryExecutor
from modules.result_visualizer import build_chart
from modules.schema_extractor import extract_table_schema
from modules.text_to_sql import TextToSQLConverter

TESTS_DIR = Path(__file__).resolve().parent


def test_end_to_end_sales_analytics_pipeline() -> None:
    db = DatabaseManager(":memory:")
    csv_info = load_csv(TESTS_DIR / "sample_sales.csv", db=db, table_name="sales")
    assert csv_info.row_count == 12

    schema = extract_table_schema(db, "sales")
    converter = TextToSQLConverter()
    executor = QueryExecutor(db)

    # Grouped aggregation
    gen = converter.generate("Show total revenue by region", schema)
    assert gen.ok
    res = executor.execute(gen.sql, params=gen.params)
    assert res.success
    assert len(res.dataframe) == 4  # North, South, East, West

    # Verify total matches sum of sample_sales.csv
    total_col = res.dataframe.columns[1]
    assert res.dataframe[total_col].sum() == pytest.approx(8790.0)

    # Chart generation returns a Plotly bar figure
    viz = build_chart(res.dataframe, title="Revenue by Region")
    assert viz.figure is not None
    assert viz.chart_type == "bar"
    db.close()


def test_end_to_end_employee_crud_cycle() -> None:
    db = DatabaseManager(":memory:")
    load_csv(TESTS_DIR / "sample_employees.csv", db=db, table_name="employees")
    schema = extract_table_schema(db, "employees")
    converter = TextToSQLConverter()
    executor = QueryExecutor(db)

    # 1. SELECT with WHERE filter
    sel_gen = converter.generate("Show employees earning above 50000", schema)
    sel_res = executor.execute(sel_gen.sql, params=sel_gen.params)
    assert sel_res.success
    assert len(sel_res.dataframe) == 7

    # 2. INSERT (blocked until confirmed)
    ins_gen = converter.generate(
        "Insert employeeid=11, name='Maya', department='Engineering', location='North', salary=90000, experienceyears=6",
        schema,
    )
    assert ins_gen.ok
    ins_pending = executor.execute(ins_gen.sql, params=ins_gen.params, confirmed=False)
    assert ins_pending.requires_confirmation
    ins_done = executor.execute(ins_gen.sql, params=ins_gen.params, confirmed=True)
    assert ins_done.success
    assert db.get_row_count("employees") == 11

    # 3. UPDATE (confirmed)
    upd_gen = converter.generate("Update salary=96000 where name='Maya'", schema)
    assert upd_gen.ok
    upd_done = executor.execute(upd_gen.sql, params=upd_gen.params, confirmed=True)
    assert upd_done.success
    assert upd_done.rows_affected == 1

    # 4. DELETE (confirmed)
    del_gen = converter.generate("Delete record where name='Maya'", schema)
    assert del_gen.ok
    del_done = executor.execute(del_gen.sql, params=del_gen.params, confirmed=True)
    assert del_done.success
    assert db.get_row_count("employees") == 10
    db.close()
