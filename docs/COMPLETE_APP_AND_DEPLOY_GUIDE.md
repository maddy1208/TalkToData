# TalkToData — Complete App Architecture & Free Deployment Guide

This guide explains **everything** about how TalkToData works — what powers the frontend, what powers the backend, how CSV uploads become SQLite tables, how plain-English questions turn into safe SQL queries, how charts are picked, and how to deploy the app **for free**.

> **Honest Scope Note:** This version (Basic V1) uses a **deterministic rule-based Text-to-SQL engine** running offline on **Python + SQLite**. LLM fine-tuning (LoRA), RAG vector retrieval, ChromaDB/FAISS, and Spider/WikiSQL benchmark evaluation are planned future phases and are **not** implemented yet.

---

## 1. Big-Picture Architecture

```text
  User uploads CSV file
           │
           ▼
  [modules/csv_handler.py]
    • Validates file & rejects empty/corrupt CSVs
    • Cleans headers & deduplicates duplicate column names
    • Infers SQLite data types (INTEGER, REAL, TEXT)
    • Inserts rows into SQLite table via Pandas
           │
           ▼
  [database/connection.py]  ◄──── Local SQLite file (data/talktodata.db)
    • WAL mode + 15s busy timeout (no locking hangs on consecutive queries)
           │
           ▼
  [modules/schema_extractor.py]
    • Reads column names, SQLite types, row count, null count,
      distinct count, and sample values from SQLite
           │
           ▼
  User types a plain-English question (or writes direct SQL)
           │
           ▼
  [modules/text_to_sql.py]
    • Detects intent: SELECT / INSERT / UPDATE / DELETE
    • Matches schema columns using exact, alias, synonym & span-overlap rules
    • Builds parameterized SQLite SQL (? placeholders)
           │
           ▼
  [modules/sql_validator.py]
    • Parses SQL AST via SQLGlot (not fragile keyword checks!)
    • Blocks DROP, ALTER, CREATE, PRAGMA, ATTACH, system tables & multi-statements
    • Checks columns exist & placeholder count matches parameter count
           │
           ▼
  [modules/query_executor.py]
    • SELECT runs immediately
    • INSERT / UPDATE / DELETE pauses, previews affected rows,
      and requires explicit user confirmation before committing
           │
           ▼
  [app.py + modules/result_visualizer.py]
    • Shows generated SQL, status badge, full-width Results table + CSV export
    • Builds clean Plotly chart (Bar, Scatter, Histogram, or scalar KPI)
```

---

## 2. Tech Stack — What We Use & Why

| Layer                      | Technology                            | Role in TalkToData                                                                                         |
| -------------------------- | ------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| **Frontend (UI)**          | **Streamlit** + custom CSS            | Web interface, sidebar navigation, file uploader, forms, data tables, popovers, responsive mobile layout   |
| **Visualizations**         | **Plotly** (`plotly.express`)         | Interactive charts (Bar, Scatter, Histogram) rendered directly inside Streamlit                            |
| **Backend Logic**          | **Python 3.10+**                      | Core modules for parsing CSVs, generating SQL, validating queries, and handling execution                  |
| **CSV & Stats Processing** | **Pandas**                            | Reads CSV files, handles missing values, computes summary statistics (`describe()`), exports CSV downloads |
| **Database**               | **SQLite** via built-in **`sqlite3`** | Zero-server local relational database stored in `data/talktodata.db`                                       |
| **SQL Parser & Security**  | **SQLGlot**                           | Parses SQL into an Abstract Syntax Tree (AST) to safely allow only single CRUD statements                  |
| **Automated Testing**      | **Pytest**                            | Tests CSV ingestion, Text-to-SQL generation, validator safety, executor confirmation, and end-to-end flows |

No paid APIs, API keys, Docker, PostgreSQL, or MySQL server are required.

---

## 3. What Each File Does

```text
TalkToData/
├── app.py                        # Streamlit frontend (layout, CSS, state, caching, tabs)
├── .streamlit/config.toml        # Light white + orange-red Streamlit theme config
├── requirements.txt              # Python package list (used locally & for free cloud deploys)
├── setup_and_run.py              # One-command cross-platform setup, test, run & ZIP builder
├── database/
│   └── connection.py             # Safe SQLite manager (WAL mode, timeouts, identifier quoting)
├── modules/
│   ├── csv_handler.py            # CSV loading, header cleaning, type detection, stats
│   ├── schema_extractor.py       # Reads table schema & sample values from SQLite
│   ├── text_to_sql.py            # Modular rule-based plain-English → SQL engine
│   ├── sql_validator.py          # SQLGlot AST parser & security validator
│   ├── query_executor.py         # Controlled runner + confirmation gate for write ops
│   ├── result_visualizer.py      # Smart Plotly chart selector (skips ID/ordinal columns)
│   └── future_interfaces.py      # Abstract stubs for future LLM / LoRA / RAG upgrades
├── dummy/dataset/                # 4 realistic test CSV datasets (sales, employees, inventory, grades)
├── tests/                        # Pytest unit & integration tests + sample CSVs
├── scripts/                      # self_check.py & run_tests.py
└── docs/                         # Project reports, viva Q&As, setup & deployment guides
```

---

## 4. How Query Generation Works (Step-by-Step)

Everything happens inside `modules/text_to_sql.py` (`TextToSQLConverter.generate(question, schema)`):

1. **Normalize text:** Lowercases, trims punctuation, and handles symbols (`>`, `<`, `>=`, `<=`, `!=`, `%`, `$`).
2. **Detect intent:** Checks whether the user wants `INSERT`, `UPDATE`, `DELETE`, or `SELECT`.
3. **Smart column matching (`_find_columns`):**
   - Generates aliases from real column names (e.g., `math_score` → `"math score"`, `"math"`; `cs_score` → `"cs score"`, `"cs"`, `"computer science"`; `attendance_pct` → `"attendance"`, `"percentage"`).
   - Uses **span-overlap resolution**: exact/longer matches claim their words first so `"math score"` does **not** accidentally match `"science_score"`, and `"student name"` does **not** match `"student_id"`.
   - Masks out matched string filter values (like `"Data Science"`) before choosing `SELECT` projection columns so values never pull unrelated columns into the output.
   - Prefers non-ID, non-ordinal columns (`pick_primary_metric`, `pick_primary_category`, `pick_primary_label`) so defaults never pick `student_id` or `semester`.
4. **Extract filters & clauses:**
   - **Numeric comparisons:** `above 75000`, `below 50`, `at least 80`, `>= 90`
   - **Ranges:** `between 70 and 90` → `BETWEEN ? AND ?`
   - **Text matching:** `contains Tech`, `starts with A`, `ends with s` → `LOWER(col) LIKE LOWER(?)`
   - **Null checks:** `is null`, `is not null`
   - **Column-to-column:** `stock_qty < reorder_level` → `"stock_qty" < "reorder_level"`
   - **Compound filters:** multiple `AND` conditions combined cleanly
   - **Sample-value matching:** finds matching categorical values directly from the table (e.g. `Data Science`, `Online`, `Engineering`)
5. **Aggregations & grouping:**
   - Detects `SUM`, `AVG`, `MIN`, `MAX`, `COUNT`, `DISTINCT`
   - Detects `GROUP BY` (`by region`, `per department`)
   - Moves aggregate conditions (`departments with average salary above 75000`) into **`HAVING AVG("salary") > ?`** instead of `WHERE`
   - Disambiguates `Top 5 students by cs score` (`ORDER BY "cs_score" DESC LIMIT 5`) vs `Top 3 regions by revenue` (`GROUP BY "region" ORDER BY SUM("revenue") DESC LIMIT 3`)
   - Handles superlative row lookups (`who has the highest salary?`, `lowest attendance student`, `most expensive item`) as `ORDER BY ... LIMIT 1`
6. **Safe write operations (`INSERT`, `UPDATE`, `DELETE`):**
   - Builds parameterized SQLite queries (`?` placeholders) so user values are never concatenated into raw SQL.
   - Supports arithmetic updates like `increase salary by 10% where department = Engineering` (`ROUND("salary" * ?, 2)` with `1.1`) and `decrease stock_qty by 5 where category = Electronics` (`ROUND("stock_qty" + ?, 2)` with `-5`).

### Worked Examples

| Plain-English Question                                  | Generated SQL                                                                                                                                              | Bound Parameters       |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- |
| `Average math score by program`                         | `SELECT "program", ROUND(AVG("math_score"), 2) AS "avg_math_score" FROM "student_grades" GROUP BY "program" ORDER BY "avg_math_score" DESC;`               | `()`                   |
| `Top 5 students by cs score`                            | `SELECT "student_name", "cs_score" FROM "student_grades" ORDER BY "cs_score" DESC LIMIT 5;`                                                                | `()`                   |
| `Departments with average salary above 75000`           | `SELECT "department", ROUND(AVG("salary"), 2) AS "avg_salary" FROM "employees" GROUP BY "department" HAVING AVG("salary") > ? ORDER BY "avg_salary" DESC;` | `(75000,)`             |
| `Show items where stock_qty < reorder_level`            | `SELECT * FROM "retail_inventory" WHERE "stock_qty" < "reorder_level";`                                                                                    | `()`                   |
| `Increase salary by 10% where department = Engineering` | `UPDATE "employees" SET "salary" = ROUND("salary" * ?, 2) WHERE LOWER("department") = LOWER(?);`                                                           | `(1.1, 'Engineering')` |

---

## 5. How Security & Safe Execution Work

1. **SQLGlot AST Validation (`sql_validator.py`):**
   - Parses every query with SQLite dialect rules.
   - Rejects multiple statements (`SELECT ...; DROP TABLE ...;`).
   - Rejects dangerous commands (`DROP`, `ALTER`, `CREATE`, `ATTACH`, `DETACH`, `PRAGMA`, `VACUUM`).
   - Blocks access to internal `sqlite_*` tables.
   - Verifies referenced tables/columns exist and `?` placeholder counts match bound values.
2. **Confirmation Gate (`query_executor.py`):**
   - `SELECT` executes right away.
   - `INSERT`, `UPDATE`, and `DELETE` **never execute automatically** — they first run a preview `SELECT` showing the exact affected rows and wait for the user to click **Confirm** or **Cancel**.
3. **Identifier Escaping (`database/connection.py`):**
   - All CSV column and table names are sanitized and wrapped in double quotes (`"col_name"`).

---

## 6. How Visualization Works

Inside `modules/result_visualizer.py`:

- **1 row × 1 column:** Displayed as a clean large KPI number.
- **Category + numeric column:** Orange-red bar chart (skips ID and ordinal columns like `student_id` and `semester`).
- **2+ numeric columns:** Orange-red scatter plot.
- **1 numeric column (many rows):** Orange-red histogram distribution.
- **No numeric columns:** Shows a friendly caption and relies on the table view.

---
