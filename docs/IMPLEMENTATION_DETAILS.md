# TalkToData — Implementation Details

This document explains how each Python module in TalkToData V1 works internally.

---

## 1. `database/connection.py`
- **Portability:** Resolves `PROJECT_ROOT` using `Path(__file__).resolve().parent.parent`, storing the default SQLite file at `data/talktodata.db` relative to the project folder. No OS-specific paths are hardcoded.
- **Identifier Safety:** `sanitize_identifier()` converts arbitrary CSV filenames and headers into clean lowercase SQLite names and appends `_col` to reserved SQL keywords (`select`, `order`, `group`, etc.). `quote_identifier()` safely double-quotes identifiers.
- **Transaction Safety:** `DatabaseManager.connect()` is a context manager that commits on normal exit, rolls back on any exception, and closes file connections cleanly. It also supports `":memory:"` databases with a persistent connection for fast isolated testing.

---

## 2. `modules/csv_handler.py`
- **File & Size Validation:** Rejects empty files, non-`.csv` extensions, binary content containing null bytes, and files above 25 MB.
- **Encoding Fallback:** Attempts decoding in order: `utf-8-sig`, `utf-8`, `latin-1`, `cp1252`, logging a warning if a fallback encoding was required.
- **Delimiter Sniffing:** Uses `pd.read_csv(io.StringIO(decoded), sep=None, engine="python")` to handle comma- or semicolon-delimited CSVs gracefully.
- **Duplicate Header Handling:** `_deduplicate_columns()` renames repeated headers (e.g., `name`, `name_2`) while preserving a mapping to original header names.
- **SQLite Type Inference:** `infer_sqlite_type()` inspects non-null values and maps booleans/whole numbers (including floats caused by NaNs) to `INTEGER`, fractional numbers to `REAL`, and everything else to `TEXT`.
- **Missing Values & Stats:** Blank strings are converted to `None` (stored as SQL `NULL`). Missing counts per column and numeric summary statistics (`count`, `sum`, `mean`, `min`, `max`) are returned in `CSVLoadResult`.
- **Atomic Ingestion:** Drops any prior table with the same sanitized name, creates a new typed table, and bulk-inserts normalized rows using parameterized `executemany()`.

---

## 3. `modules/schema_extractor.py`
- Queries `PRAGMA table_info("<table>")` to fetch column names, types, `notnull`, and primary key flags.
- Computes exact row count, `NULL` count per column, distinct value count, and up to 5 non-null sample values per column.
- Provides convenience properties on `TableSchema`: `column_names`, `numeric_columns`, `text_columns`, `get_column()`, `to_prompt_text()` (designed for future LLM/RAG prompts), and `to_dict()`.

---

## 4. `modules/text_to_sql.py`
The baseline uses a deterministic, schema-aware rule engine (`TextToSQLConverter`):
- **Intent Routing:** Detects leading write verbs (`insert`/`add`, `update`/`change`/`set`/`modify`, `delete`/`remove`); otherwise routes to `SELECT`.
- **Column Matching:** `_find_columns()` matches exact names, underscore-to-space forms, and simple singular/plural variants (e.g., `product` ↔ `products`).
- **Aggregation Detection:** Maps synonyms for `AVG` (`average`, `avg`, `mean`), `SUM` (`total`, `sum`, `overall`), `MAX` (`maximum`, `highest`, `largest`), `MIN` (`minimum`, `lowest`, `smallest`), and `COUNT` (`count`, `how many`, `number of`).
- **Grouping (`GROUP BY`):** Detects `by`, `per`, `for each`, `grouped by`, pairs the grouping column with the matched numeric column (or `COUNT(*)`), and orders descending by default.
- **Filtering (`WHERE`):**
  1. Parses explicit comparisons (`above`, `over`, `below`, `under`, `>=`, `<=`, `!=`, `=`, `is`).
  2. Falls back to implicit numeric filters (e.g., `"earning above 50000"`).
  3. Matches known categorical sample values (e.g., `"in North"`).
  4. Always emits `?` placeholders with typed bound parameters.
- **Ordering & Limits:** Supports `TOP N`, `FIRST N`, `LIMIT N`, `BOTTOM N`, `ORDER BY`, `ascending`/`descending`.
- **CRUD Generation:**
  - `INSERT` requires explicit `column=value` pairs, validates column names and numeric types, and returns parameterized `VALUES (?, ...)`.
  - `UPDATE` parses `SET` pairs and optional `WHERE` conditions, building a companion `preview_where_sql` query to inspect affected rows.
  - `DELETE` strictly requires an explicit `WHERE` clause and produces a companion `preview_where_sql` query.

---

## 5. `modules/sql_validator.py`
Unlike naive regex blacklists, `SQLValidator` parses every query with **SQLGlot** (`read="sqlite"`):
- Rejects empty inputs, syntax errors, and multi-statement strings (`SELECT ...; DROP ...`).
- Restricts top-level AST nodes to `exp.Select`, `exp.Insert`, `exp.Update`, and `exp.Delete`.
- Walks the entire AST to block forbidden nodes (`Drop`, `Alter`, `Create`, `Pragma`, `Attach`, `Detach`, `Vacuum`, `Command`, `Transaction`, `Merge`, `Replace`, etc.) and dangerous functions (`load_extension`, `writefile`, `readfile`, `fts3_tokenizer`).
- Blocks access to internal `sqlite_*` tables.
- Verifies that supplied parameter count matches the number of `?` placeholders in the AST.
- Checks table and column existence against the live SQLite schema.
- Flags `requires_confirmation = True` for all write statements and emits a warning if an `UPDATE`/`DELETE` has no `WHERE` clause.

---

## 6. `modules/query_executor.py`
Controlled single gateway to SQLite execution:
- Calls `SQLValidator.validate()` on every query — even if `confirmed=True`.
- Runs `SELECT` queries via `pd.read_sql_query()` with bound parameters.
- For `INSERT`, `UPDATE`, or `DELETE`, when `confirmed=False`, executes only the validated preview `SELECT` (for `UPDATE`/`DELETE`) and returns a `PendingModification` object containing the normalized SQL, bound parameters, row estimate, and affected-row DataFrame preview.
- Only when `confirmed=True` does it execute the parameterized write inside a SQLite transaction and return the affected row count.

---

## 7. `modules/result_visualizer.py`
Inspects the returned DataFrame and selects an appropriate Plotly figure:
- **Empty:** Returns `none` (no chart).
- **1×1 scalar:** Returns `kpi` (shown cleanly as a metric/value instead of a single bar).
- **Category + numeric column(s):** Builds a Plotly Express bar chart (up to 20 rows).
- **Two or more numeric columns:** Builds a scatter plot (up to 100 points).
- **Single numeric column with multiple rows:** Builds a histogram distribution.

---

## 8. `app.py` (Streamlit Frontend)
Applies a clean light-surface layout (`#f5f7fb` canvas, `#18212f` ink, `#315efb` royal-blue accent) inspired by the uploaded HTML/CSS frontend files, organized into:
- Sidebar: CSV upload, sample dataset buttons (`Sales CSV`, `Employees CSV`), active table selector, and schema inspector.
- Main view: Responsive hero header, 4-metric KPI strip, and 4 tabs (`Ask in Plain English`, `Direct SQL (Validated)`, `Dataset Preview & Stats`, `Query History`).
- Built-in confirmation banner displaying SQL, bound parameters, warnings, affected-row previews, and explicit Confirm / Cancel buttons.

---

## 9. `modules/future_interfaces.py`
Defines abstract base classes (`BaseTextToSQLModel`, `BaseSchemaRetriever`, `BaseVectorStore`, `BaseBenchmarkEvaluator`) and an explicit `FutureLLMAdapterPlaceholder` raising `NotImplementedError`. These establish clean contracts for Phase 2 without pretending AI features are implemented today.
