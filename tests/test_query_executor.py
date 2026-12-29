"""Automated tests for controlled SQLite query execution and write confirmation."""

from __future__ import annotations

from database.connection import DatabaseManager
from modules.csv_handler import load_csv
from modules.query_executor import QueryExecutor


def _setup_executor():
    db = DatabaseManager(":memory:")
    load_csv(
        b"OrderID,Product,Region,Revenue\n"
        b"1,Laptop,North,1200\n"
        b"2,Phone,South,800\n"
        b"3,Tablet,East,400\n",
        db=db,
        table_name="sales",
        source_name="sales.csv",
    )
    return db, QueryExecutor(db)


def test_select_executes_without_confirmation() -> None:
    db, executor = _setup_executor()
    res = executor.execute('SELECT "product", "revenue" FROM "sales" ORDER BY "revenue" DESC;')
    assert res.success
    assert res.operation == "SELECT"
    assert len(res.dataframe) == 3
    assert res.dataframe.iloc[0]["product"] == "Laptop"
    db.close()


def test_insert_requires_confirmation_then_persists() -> None:
    db, executor = _setup_executor()
    sql = 'INSERT INTO "sales" ("orderid", "product", "region", "revenue") VALUES (?, ?, ?, ?);'
    params = (4, "Monitor", "West", 600)

    # First call WITHOUT confirmation must NOT alter the database
    pending = executor.execute(sql, params=params, confirmed=False)
    assert not pending.success
    assert pending.requires_confirmation is True
    assert db.get_row_count("sales") == 3

    # Second call WITH explicit confirmation executes atomically
    done = executor.execute(sql, params=params, confirmed=True)
    assert done.success
    assert done.rows_affected == 1
    assert db.get_row_count("sales") == 4
    db.close()


def test_update_preview_and_confirmed_execution() -> None:
    db, executor = _setup_executor()
    sql = 'UPDATE "sales" SET "revenue" = ? WHERE "orderid" = ?;'
    preview_sql = 'SELECT * FROM "sales" WHERE "orderid" = ?;'

    pending = executor.execute(
        sql,
        params=(1500, 1),
        confirmed=False,
        preview_where_sql=preview_sql,
        preview_where_params=(1,),
    )
    assert pending.requires_confirmation is True
    assert pending.pending_modification is not None
    assert pending.pending_modification.affected_rows_count == 1

    # Confirm update
    done = executor.execute(sql, params=(1500, 1), confirmed=True)
    assert done.success
    assert done.rows_affected == 1

    check = executor.execute('SELECT "revenue" FROM "sales" WHERE "orderid" = ?;', params=(1,))
    assert check.dataframe.iloc[0]["revenue"] == 1500
    db.close()


def test_delete_requires_confirmation_and_removes_record() -> None:
    db, executor = _setup_executor()
    sql = 'DELETE FROM "sales" WHERE "orderid" = ?;'
    preview_sql = 'SELECT * FROM "sales" WHERE "orderid" = ?;'

    pending = executor.execute(
        sql,
        params=(2,),
        confirmed=False,
        preview_where_sql=preview_sql,
        preview_where_params=(2,),
    )
    assert pending.requires_confirmation is True
    assert db.get_row_count("sales") == 3

    done = executor.execute(sql, params=(2,), confirmed=True)
    assert done.success
    assert done.rows_affected == 1
    assert db.get_row_count("sales") == 2
    db.close()


def test_executor_blocks_drop_statement_even_if_confirmed() -> None:
    db, executor = _setup_executor()
    res = executor.execute("DROP TABLE sales;", confirmed=True)
    assert not res.success
    assert res.error is not None
    assert db.table_exists("sales")
    db.close()
