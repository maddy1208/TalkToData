# TalkToData — Project Documentation (Basic Working Prototype V1)

## 1. Abstract
TalkToData is a lightweight, offline-capable natural-language data analytics web application designed to help non-technical users query CSV datasets without writing SQL manually. Users upload any standard CSV file, which is automatically parsed, profiled, and loaded into a local SQLite database table. Plain-English questions and data-modification requests are translated by a modular, deterministic rule-based Text-to-SQL engine into parameterized SQLite queries. Every generated or manually entered SQL statement is verified at the Abstract Syntax Tree (AST) level using SQLGlot before reaching the controlled SQLite execution layer. Modifying operations (`INSERT`, `UPDATE`, `DELETE`) display affected records and require explicit user confirmation. Results are presented as tabular views, plain-English explanations, and interactive Plotly charts.

> **Note:** This V1 release is a foundational working prototype. It intentionally uses rule-based Text-to-SQL rather than LoRA fine-tuning or Retrieval-Augmented Generation (RAG). Those research extensions are planned for Phase 2 and are documented separately.

## 2. Introduction
Modern teams rely heavily on tabular data stored in spreadsheets and CSV exports. While SQL is the standard language for querying structured data, non-technical analysts, students, and small-business owners often face a steep learning curve when formulating aggregations, filters, groupings, and safe updates. TalkToData bridges that gap by offering a clean, self-contained local interface where natural language maps transparently to real, auditable SQL queries.

## 3. Problem Statement
- Writing accurate SQL queries requires familiarity with table schemas, column names, aggregate functions, and filtering syntax.
- Many cloud-based natural-language analytics tools require paid API keys, send private datasets to external servers, or depend on complex database deployments (PostgreSQL, MySQL, Docker).
- Allowing unvalidated SQL execution risks accidental data loss, SQL injection, or destructive schema changes (`DROP`, `ALTER`, `CREATE`).

## 4. Existing System
Traditional approaches fall into two categories:
1. **Manual Spreadsheet / SQL Tools:** Users filter CSV files manually in Excel or write raw SQL in database clients. This is error-prone for repetitive aggregation and difficult for beginners.
2. **Cloud LLM BI Tools:** Commercial tools translate English to SQL via remote APIs. While expressive, they incur recurring costs, expose local data externally, require internet access, and can hallucinate unsafe SQL.

## 5. Proposed System (Basic Working Prototype V1)
TalkToData V1 provides a transparent, zero-cost, offline prototype that:
- Runs entirely on a local computer using Python 3.10+ and embedded SQLite.
- Dynamically detects column names, SQLite data types, null counts, and summary statistics for any uploaded CSV.
- Translates plain-English queries into parameterized SQL using a modular, explainable rule-based engine.
- Enforces AST-based SQL validation with SQLGlot before any query executes.
- Protects write operations (`INSERT`, `UPDATE`, `DELETE`) behind previewing and explicit confirmation.
- Visualizes query outputs automatically with Plotly and records session query history.

## 6. Objectives
1. Enable frictionless CSV upload with automatic schema detection and data quality checks.
2. Convert common natural-language analytical questions and CRUD commands into accurate, parameterized SQL.
3. Prevent unsafe SQL operations using structured AST parsing rather than keyword matching alone.
4. Provide portable, automated setup scripts so the project moves cleanly between Windows, Linux, and macOS.
5. Verify every core module through automated Pytest unit and integration tests.
6. Preserve clean abstract interfaces for future integration of LoRA-tuned LLMs, RAG, ChromaDB/FAISS, and Spider/WikiSQL evaluation.

## 7. Requirements

### Functional Requirements
- Upload and parse `.csv` files (handling UTF-8, Latin-1, CP1252 encodings, empty rows, duplicate headers, and missing values).
- Dynamically create typed SQLite tables (`INTEGER`, `REAL`, `TEXT`).
- Support `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `WHERE`, `SUM`, `AVG`, `MIN`, `MAX`, `COUNT`, `GROUP BY`, `ORDER BY`, and `LIMIT` / `TOP N`.
- Preview affected records and request confirmation before executing `INSERT`, `UPDATE`, or `DELETE`.
- Block `DROP`, `ALTER`, `CREATE`, `PRAGMA`, `ATTACH`, `DETACH`, forbidden functions, and multi-statement SQL.
- Show generated SQL, bound parameters, execution status, explanation, chart, and session query history.

### Non-Functional Requirements
- **Offline Operation:** Zero paid APIs, API keys, or external servers required after initial `pip install`.
- **Portability:** Uses `pathlib.Path` and relative paths only; runs on Windows, Linux, and macOS.
- **Safety:** Parameterized queries (`?` placeholders), transactional commits/rollbacks, AST allowlisting.
- **Maintainability:** Strict modular separation between UI, CSV ingestion, schema extraction, Text-to-SQL, validation, execution, and charting.

## 8. System Architecture
```text
User (Browser / Streamlit UI)
        │
        ▼
  app.py (Session State & Responsive Layout)
        ├── csv_handler.py ──────────► Pandas Parsing & Type Inference
        │                                       │
        │                                       ▼
        ├── schema_extractor.py ◄──── database/connection.py (SQLite)
        │                                       ▲
        ├── text_to_sql.py ──────────► Parameterized SQL + Explanation
        │                                       │
        ├── sql_validator.py ────────► SQLGlot AST Safety & Schema Check
        │                                       │
        ├── query_executor.py ───────► Read-Only SELECT / Confirmed CRUD
        │                                       │
        └── result_visualizer.py ────► Plotly Express Figures
```

## 9. Modules Overview
- **`app.py`:** Streamlit frontend managing dataset uploads, sample loading, natural-language query entry, confirmation dialogs, direct SQL testing, preview tables, and session history.
- **`database/connection.py`:** Portable SQLite connection wrapper with identifier sanitization, context-managed transactions, and table helpers.
- **`modules/csv_handler.py`:** Reads uploaded CSV bytes/paths, handles encoding and malformed inputs, detects missing values, infers SQLite affinities, and creates typed tables atomically.
- **`modules/schema_extractor.py`:** Introspects live SQLite tables via `PRAGMA table_info`, computes null/distinct counts, extracts sample values, and formats prompt-ready schema descriptions.
- **`modules/text_to_sql.py`:** Deterministic rule-based Natural Language to SQL generator supporting analytics and CRUD operations with parameterized queries.
- **`modules/sql_validator.py`:** SQLGlot-powered AST validator enforcing a strict single-statement CRUD allowlist, blocking DDL/system tables/unsafe functions, and verifying schema and parameter counts.
- **`modules/query_executor.py`:** Controlled execution gate that validates every query, previews affected records for write queries, enforces confirmation, and runs SQLite transactions cleanly.
- **`modules/result_visualizer.py`:** Automatically generates Plotly bar charts, scatter plots, or histograms matched to the returned DataFrame columns.
- **`modules/future_interfaces.py`:** Abstract base classes documenting extension points for Phase-2 LLM, RAG, vector store, LoRA, and benchmark modules.

## 10. Workflow
1. User uploads a CSV file (or selects `sample_sales.csv` / `sample_employees.csv`).
2. `csv_handler.py` parses and validates the file, then populates a dynamic SQLite table.
3. `schema_extractor.py` inspects the live table schema and displays row/column/null metadata.
4. User enters a plain-English question (or clicks a suggestion chip).
5. `text_to_sql.py` generates a parameterized SQL query and plain-English explanation.
6. `sql_validator.py` parses the SQL AST with SQLGlot and checks table/column names and safety rules.
7. `query_executor.py` executes `SELECT` immediately; for `INSERT`/`UPDATE`/`DELETE`, it previews affected rows and pauses for explicit confirmation.
8. Results are displayed as a table, explanation, status summary, and interactive Plotly chart, and logged in session history.

## 11. Advantages
- 100% free, local, and privacy-preserving (data never leaves the user's machine).
- Deterministic and transparent: users always see the exact SQL and why it was generated.
- Strong defense against accidental deletions and SQL injection.
- Automated setup scripts and comprehensive Pytest suite simplify evaluation and demos.
- Clean modular design ready for Phase-2 AI upgrades.

## 12. Limitations
- Rule-based Text-to-SQL cannot handle highly ambiguous phrasing, complex multi-table JOINs, nested subqueries, or arbitrary synonyms not captured by rules.
- Single-table queries are the primary focus in V1.
- Write commands (`INSERT`, `UPDATE`, `DELETE`) require semi-structured `column=value` syntax for reliable safety.
- No semantic vector search, LoRA fine-tuning, or LLM reasoning is included yet.
- Session query history is stored in Streamlit memory and resets when the server restarts.

## 13. Conclusion
TalkToData V1 establishes a reliable, secure, offline, and testable baseline for natural-language data analytics over CSV datasets. By separating the user interface, schema introspection, query generation, AST validation, and execution cleanly, the project satisfies current demonstration requirements while offering a disciplined foundation for Phase-2 LLM, LoRA, and RAG integration.
