"""AST-based SQL validation and safety enforcement powered by SQLGlot.

This module intentionally does NOT rely on fragile keyword blacklists.
Every query is parsed into an abstract syntax tree (AST) using SQLGlot
with the SQLite dialect, verified to contain exactly one permitted
statement (SELECT, INSERT, UPDATE, or DELETE), and checked against the
active SQLite table schema.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from modules.schema_extractor import TableSchema

ALLOWED_OPERATIONS = ("SELECT", "INSERT", "UPDATE", "DELETE")

# Expressions explicitly prohibited anywhere in an AST
FORBIDDEN_NODE_NAMES = (
    "Drop",
    "Alter",
    "Create",
    "Command",
    "Pragma",
    "Attach",
    "Detach",
    "Vacuum",
    "Transaction",
    "Commit",
    "Rollback",
    "Grant",
    "Revoke",
    "Merge",
    "TruncateTable",
    "Replace",
)

FORBIDDEN_FUNCTIONS = {
    "load_extension",
    "fts3_tokenizer",
    "writefile",
    "readfile",
}


@dataclass
class ValidationResult:
    """Outcome of parsing and validating a SQL statement."""

    is_valid: bool
    operation: str = "UNKNOWN"
    normalized_sql: str = ""
    requires_confirmation: bool = False
    tables_referenced: List[str] = field(default_factory=list)
    has_where_clause: bool = False
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class SQLValidator:
    """Validate SQL statements using SQLGlot AST inspection and schema checks."""

    def __init__(self, dialect: str = "sqlite") -> None:
        self.dialect = dialect

    def validate(
        self,
        sql: str,
        params: Optional[Tuple[object, ...] | List[object]] = None,
        schema: Optional[Dict[str, TableSchema]] = None,
        allow_writes: bool = True,
    ) -> ValidationResult:
        """Parse and validate a single SQL statement against safety rules."""
        if not sql or not str(sql).strip():
            return ValidationResult(
                is_valid=False,
                errors=["SQL query cannot be empty."],
            )

        raw_sql = str(sql).strip()
        # Reject trailing multiple statements (note: sqlglot.parse handles ';')
        try:
            parsed_statements = sqlglot.parse(raw_sql, read=self.dialect)
        except ParseError as exc:
            return ValidationResult(
                is_valid=False,
                errors=[f"SQL syntax error: {exc}"],
            )

        non_empty = [stmt for stmt in parsed_statements if stmt is not None]
        if len(non_empty) == 0:
            return ValidationResult(
                is_valid=False,
                errors=["No executable SQL statement was found."],
            )
        if len(non_empty) > 1:
            return ValidationResult(
                is_valid=False,
                errors=[
                    "Multiple SQL statements in one query are blocked for safety. "
                    "Submit exactly one statement at a time."
                ],
            )

        stmt = non_empty[0]

        # Determine statement type using AST class checks
        if isinstance(stmt, exp.Select):
            operation = "SELECT"
        elif isinstance(stmt, exp.Insert):
            operation = "INSERT"
        elif isinstance(stmt, exp.Update):
            operation = "UPDATE"
        elif isinstance(stmt, exp.Delete):
            operation = "DELETE"
        else:
            return ValidationResult(
                is_valid=False,
                operation=stmt.__class__.__name__.upper(),
                errors=[
                    f"Statement type '{stmt.__class__.__name__.upper()}' is not allowed. "
                    f"Only {', '.join(ALLOWED_OPERATIONS)} are permitted."
                ],
            )

        errors: List[str] = []
        warnings: List[str] = []

        if operation != "SELECT" and not allow_writes:
            errors.append(f"{operation} statements are disabled in read-only mode.")

        # Walk the entire AST to block hidden forbidden constructs or functions
        for node in stmt.walk():
            node_name = node.__class__.__name__
            if node_name in FORBIDDEN_NODE_NAMES:
                errors.append(f"Forbidden SQL construct detected: {node_name.upper()}.")
            if isinstance(node, exp.Anonymous):
                fn_name = str(node.name).lower()
                if fn_name in FORBIDDEN_FUNCTIONS:
                    errors.append(f"Forbidden SQL function detected: {fn_name}().")
            if isinstance(node, exp.Func):
                fn_name = str(node.sql_name()).lower()
                if fn_name in FORBIDDEN_FUNCTIONS:
                    errors.append(f"Forbidden SQL function detected: {fn_name}().")

        # Validate parameter placeholder count when parameters are supplied
        placeholder_count = sum(1 for node in stmt.walk() if isinstance(node, exp.Placeholder))
        if params is not None:
            if len(params) != placeholder_count:
                errors.append(
                    f"Parameter count mismatch: SQL has {placeholder_count} placeholder(s), "
                    f"but {len(params)} parameter value(s) were supplied."
                )

        # Extract referenced table names from AST
        cte_names: Set[str] = {
            cte.alias_or_name.lower() for cte in stmt.find_all(exp.CTE) if cte.alias_or_name
        }
        tables_found: List[str] = []
        for tbl in stmt.find_all(exp.Table):
            tname = tbl.name
            if not tname:
                continue
            if tname.lower() in cte_names:
                continue
            if tname.lower().startswith("sqlite_"):
                errors.append(f"Access to internal SQLite table '{tname}' is not allowed.")
            if tname not in tables_found:
                tables_found.append(tname)

        if not tables_found and operation in ("INSERT", "UPDATE", "DELETE"):
            errors.append(f"{operation} statement must target a valid table.")

        # Validate table and column names against the active database schema
        if schema is not None:
            schema_lower = {k.lower(): v for k, v in schema.items()}
            valid_tables: List[TableSchema] = []
            for tname in tables_found:
                ts = schema_lower.get(tname.lower())
                if ts is None:
                    available = ", ".join(sorted(schema.keys())) or "none"
                    errors.append(
                        f"Table '{tname}' does not exist. Available table(s): {available}."
                    )
                else:
                    valid_tables.append(ts)

            if valid_tables and not errors:
                # For single-table queries, strictly verify column references
                if len(valid_tables) == 1:
                    ts = valid_tables[0]
                    allowed_cols = {c.lower() for c in ts.column_names}
                    # Exclude aliases created inside SELECT projections
                    select_aliases = {
                        alias.alias.lower()
                        for alias in stmt.find_all(exp.Alias)
                        if alias.alias
                    }
                    # Also handle INSERT column list cleanly
                    if isinstance(stmt, exp.Insert) and isinstance(stmt.this, exp.Schema):
                        for col_expr in stmt.this.expressions:
                            cname = getattr(col_expr, "name", "")
                            if cname and cname.lower() not in allowed_cols:
                                errors.append(
                                    f"Column '{cname}' does not exist in table '{ts.table_name}'. "
                                    f"Valid columns: {', '.join(ts.column_names)}."
                                )
                    for col in stmt.find_all(exp.Column):
                        cname = col.name
                        if not cname or cname == "*":
                            continue
                        if cname.lower() in select_aliases and operation == "SELECT":
                            continue
                        if cname.lower() not in allowed_cols:
                            errors.append(
                                f"Column '{cname}' does not exist in table '{ts.table_name}'. "
                                f"Valid columns: {', '.join(ts.column_names)}."
                            )

        # Check WHERE clause presence for UPDATE / DELETE safety warnings
        where_node = stmt.find(exp.Where)
        has_where = where_node is not None
        if operation in ("UPDATE", "DELETE") and not has_where:
            warnings.append(
                f"This {operation} statement has NO WHERE clause and will affect ALL rows "
                f"in {', '.join(tables_found) or 'the table'}."
            )

        # Block UNION injections in non-SELECT or warn on SELECT UNION
        if operation == "SELECT" and isinstance(stmt, exp.Union):
            warnings.append("Query combines multiple result sets via UNION.")

        requires_confirmation = operation in ("INSERT", "UPDATE", "DELETE")
        normalized_sql = stmt.sql(dialect=self.dialect)

        return ValidationResult(
            is_valid=len(errors) == 0,
            operation=operation,
            normalized_sql=normalized_sql,
            requires_confirmation=requires_confirmation,
            tables_referenced=tables_found,
            has_where_clause=has_where,
            errors=errors,
            warnings=warnings,
        )
