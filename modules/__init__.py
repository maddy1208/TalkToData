"""Core modular components for TalkToData (lazy exports for clean decoupling)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

__all__ = [
    "CSVLoadResult",
    "ColumnInfo",
    "ExecutionResult",
    "GeneratedQuery",
    "PendingModification",
    "QueryExecutor",
    "SQLValidator",
    "TableSchema",
    "TextToSQLConverter",
    "ValidationResult",
    "VisualizationResult",
    "build_chart",
    "extract_database_schema",
    "extract_table_schema",
    "infer_sqlite_type",
    "load_csv",
    "load_dataframe_into_sqlite",
]

_EXPORT_MAP = {
    "CSVLoadResult": ("modules.csv_handler", "CSVLoadResult"),
    "load_csv": ("modules.csv_handler", "load_csv"),
    "load_dataframe_into_sqlite": ("modules.csv_handler", "load_dataframe_into_sqlite"),
    "infer_sqlite_type": ("modules.csv_handler", "infer_sqlite_type"),
    "ColumnInfo": ("modules.schema_extractor", "ColumnInfo"),
    "TableSchema": ("modules.schema_extractor", "TableSchema"),
    "extract_table_schema": ("modules.schema_extractor", "extract_table_schema"),
    "extract_database_schema": ("modules.schema_extractor", "extract_database_schema"),
    "GeneratedQuery": ("modules.text_to_sql", "GeneratedQuery"),
    "TextToSQLConverter": ("modules.text_to_sql", "TextToSQLConverter"),
    "SQLValidator": ("modules.sql_validator", "SQLValidator"),
    "ValidationResult": ("modules.sql_validator", "ValidationResult"),
    "ExecutionResult": ("modules.query_executor", "ExecutionResult"),
    "PendingModification": ("modules.query_executor", "PendingModification"),
    "QueryExecutor": ("modules.query_executor", "QueryExecutor"),
    "VisualizationResult": ("modules.result_visualizer", "VisualizationResult"),
    "build_chart": ("modules.result_visualizer", "build_chart"),
}


def __getattr__(name: str) -> Any:
    if name in _EXPORT_MAP:
        mod_name, attr_name = _EXPORT_MAP[name]
        module = __import__(mod_name, fromlist=[attr_name])
        return getattr(module, attr_name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


if TYPE_CHECKING:
    from modules.csv_handler import CSVLoadResult, infer_sqlite_type, load_csv, load_dataframe_into_sqlite
    from modules.query_executor import ExecutionResult, PendingModification, QueryExecutor
    from modules.result_visualizer import VisualizationResult, build_chart
    from modules.schema_extractor import ColumnInfo, TableSchema, extract_database_schema, extract_table_schema
    from modules.sql_validator import SQLValidator, ValidationResult
    from modules.text_to_sql import GeneratedQuery, TextToSQLConverter
