"""Controlled SQL execution layer with validation and confirmation safeguards."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from database.connection import DatabaseManager
from modules.schema_extractor import extract_database_schema
from modules.sql_validator import SQLValidator, ValidationResult


@dataclass
class PendingModification:
    """Represents a validated INSERT/UPDATE/DELETE awaiting explicit confirmation."""

    sql: str
    params: Tuple[Any, ...]
    operation: str
    validation: ValidationResult
    affected_rows_count: int
    affected_preview: pd.DataFrame
    explanation: str = ""


@dataclass
class ExecutionResult:
    """Structured result returned after executing (or blocking) a SQL query."""

    success: bool
    operation: str
    sql: str
    params: Tuple[Any, ...] = field(default_factory=tuple)
    dataframe: pd.DataFrame = field(default_factory=pd.DataFrame)
    rows_affected: int = 0
    message: str = ""
    validation: Optional[ValidationResult] = None
    requires_confirmation: bool = False
    pending_modification: Optional[PendingModification] = None
    error: Optional[str] = None


class QueryExecutor:
    """Safely validate, preview, and execute SQL queries against SQLite."""

    def __init__(self, db: DatabaseManager, validator: Optional[SQLValidator] = None) -> None:
        self.db = db
        self.validator = validator or SQLValidator()

    def execute(
        self,
        sql: str,
        params: Optional[Tuple[Any, ...] | List[Any]] = None,
        confirmed: bool = False,
        explanation: str = "",
        preview_where_sql: Optional[str] = None,
        preview_where_params: Optional[Tuple[Any, ...] | List[Any]] = None,
    ) -> ExecutionResult:
        """Validate a SQL statement and execute it only when safe and authorized."""
        param_tuple = tuple(params or ())
        schema = extract_database_schema(self.db)
        validation = self.validator.validate(sql, params=param_tuple, schema=schema)

        if not validation.is_valid:
            return ExecutionResult(
                success=False,
                operation=validation.operation,
                sql=sql,
                params=param_tuple,
                validation=validation,
                error=" ".join(validation.errors),
                message="Query blocked by SQL validator.",
            )

        # Read-only SELECT execution
        if validation.operation == "SELECT":
            try:
                with self.db.connect() as conn:
                    df = pd.read_sql_query(sql, conn, params=param_tuple)
                return ExecutionResult(
                    success=True,
                    operation="SELECT",
                    sql=validation.normalized_sql,
                    params=param_tuple,
                    dataframe=df,
                    rows_affected=len(df),
                    message=f"Returned {len(df)} row(s) across {len(df.columns)} column(s).",
                    validation=validation,
                )
            except Exception as exc:
                return ExecutionResult(
                    success=False,
                    operation="SELECT",
                    sql=sql,
                    params=param_tuple,
                    validation=validation,
                    error=f"SQLite execution error: {exc}",
                    message="Failed to execute SELECT query.",
                )

        # Modifying operations MUST be explicitly confirmed
        if not confirmed:
            preview_df, count = self._preview_affected_rows(
                validation=validation,
                preview_where_sql=preview_where_sql,
                preview_where_params=tuple(preview_where_params or ()),
            )
            pending = PendingModification(
                sql=validation.normalized_sql,
                params=param_tuple,
                operation=validation.operation,
                validation=validation,
                affected_rows_count=count,
                affected_preview=preview_df,
                explanation=explanation,
            )
            return ExecutionResult(
                success=False,
                operation=validation.operation,
                sql=validation.normalized_sql,
                params=param_tuple,
                validation=validation,
                requires_confirmation=True,
                pending_modification=pending,
                message=(
                    f"Confirmation required before executing {validation.operation}. "
                    f"Estimated affected row(s): {count}."
                ),
            )

        # Confirmed write execution inside an atomic SQLite transaction
        try:
            with self.db.connect() as conn:
                cursor = conn.execute(sql, param_tuple)
                affected = cursor.rowcount if cursor.rowcount >= 0 else 0
            return ExecutionResult(
                success=True,
                operation=validation.operation,
                sql=validation.normalized_sql,
                params=param_tuple,
                rows_affected=affected,
                validation=validation,
                message=f"{validation.operation} executed successfully ({affected} row(s) affected).",
            )
        except Exception as exc:
            return ExecutionResult(
                success=False,
                operation=validation.operation,
                sql=sql,
                params=param_tuple,
                validation=validation,
                error=f"SQLite write error: {exc}",
                message=f"Failed to execute {validation.operation} statement.",
            )

    def _preview_affected_rows(
        self,
        validation: ValidationResult,
        preview_where_sql: Optional[str],
        preview_where_params: Tuple[Any, ...],
    ) -> Tuple[pd.DataFrame, int]:
        """Inspect records that will be touched by an UPDATE or DELETE before execution."""
        if validation.operation == "INSERT":
            return pd.DataFrame(), 1

        if preview_where_sql:
            try:
                schema = extract_database_schema(self.db)
                p_val = self.validator.validate(
                    preview_where_sql,
                    params=preview_where_params,
                    schema=schema,
                    allow_writes=False,
                )
                if p_val.is_valid:
                    with self.db.connect() as conn:
                        df = pd.read_sql_query(
                            preview_where_sql, conn, params=preview_where_params
                        )
                    return df.head(20), len(df)
            except Exception:
                return pd.DataFrame(), 0

        return pd.DataFrame(), 0
