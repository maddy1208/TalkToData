# TalkToData — Viva Questions & Answers (45 Questions)

These 45 questions and simple, accurate answers prepare you to defend both the **implemented Basic Prototype V1** and the **planned Phase-2 architecture** honestly and clearly.

---

## Section A: Project Overview & Motivation

**1. What is TalkToData?**
TalkToData is a natural-language data analytics prototype. Users upload CSV files or conncet databse, ask questions in plain English, inspect the generated SQL query, confirm any data changes, and view results.

**2. What real-world problem does it solve?**
Many people store data in CSV spreadsheets but do not know SQL. TalkToData lets them explore and analyze structured data using plain English while keeping their data locally and transparently showing the SQL behind every answer.

**3. Is this version using an LLM, LoRA, or RAG?**
No. Version 1 is a **rule-based Text-to-SQL baseline prototype**. LoRA fine-tuning, LLM inference, RAG, ChromaDB/FAISS, and Spider/WikiSQL evaluation are planned for Phase 2, and clean abstract interfaces are provided in `modules/future_interfaces.py`.

**4. Why did you build a rule-based baseline first instead of jumping straight to LoRA?**
A rule-based baseline lets us build, test, and verify the entire CSV → SQLite → SQL Validation → Confirmation → Chart pipeline on any laptop with zero GPU or paid API cost, and gives us a clear benchmark to improve upon in Phase 2.

**5. Does TalkToData require an internet connection or API keys?**
Internet is only needed once to install Python packages (`pip install -r requirements.txt`). After that, the entire application runs completely offline with zero API keys or external servers.

**6. What tech stack did you use?**
Python 3.10+, Streamlit (frontend), Pandas (CSV processing), SQLite / `sqlite3` (embedded database), SQLGlot (SQL AST parsing and validation), Plotly (interactive charts), and Pytest (automated testing).

**7. Why did you choose SQLite instead of PostgreSQL or MySQL?**
SQLite is built directly into Python, needs no separate server or Docker setup, stores data in a single portable file, and works identically on Windows, Linux, and macOS.

**8. Why did you choose Streamlit for the frontend?**
Streamlit enables building clean, interactive Python data apps quickly with built-in file upload, session state, dataframes, forms, and Plotly chart rendering without maintaining a separate JavaScript build pipeline.

---

## Section B: CSV Processing & Schema Extraction

**9. What happens when a user uploads a CSV file?**
`csv_handler.py` validates file extension and size, decodes text safely across UTF-8/Latin-1/CP1252, parses with Pandas, drops completely empty rows, sanitizes and deduplicates column names, infers SQLite data types, creates a table, and inserts all rows using parameterized `executemany()`.

**10. How do you detect column data types automatically?**
`infer_sqlite_type()` examines each column's non-null values. Whole numbers (even if represented as floats due to missing values) become `INTEGER`, fractional numbers become `REAL`, and all other values become `TEXT`.

**11. How do you handle missing values (`NaN` or empty cells)?**
Blank strings and `NaN` values are converted to Python `None`, which SQLite stores as `NULL`. The handler also counts missing values per column and displays a warning to the user.

**12. How do you handle special characters or spaces in CSV headers?**
`sanitize_identifier()` converts headers to lowercase letters, digits, and underscores, prefixes leading digits with `t_`, avoids SQLite reserved keywords by appending `_col`, and `quote_identifier()` double-quotes all identifiers in generated SQL.

**13. What if a CSV file has duplicate column names?**
`_deduplicate_columns()` automatically appends numeric suffixes (for example, `name`, `name_2`) while preserving a mapping to the original headers.

**14. How do you handle invalid or empty CSV uploads?**
The handler raises clear `ValueError` messages for empty files, non-`.csv` extensions, binary files containing null bytes, files over 25 MB, or malformed CSV syntax, which the UI displays gracefully without crashing.

**15. What does `schema_extractor.py` do?**
It uses SQLite's `PRAGMA table_info()` to retrieve column names and types, plus lightweight SQL queries for row count, `NULL` count, distinct value count, and up to 5 sample values per column.

**16. Why are sample values collected during schema extraction?**
They help the rule-based engine recognize categorical filter values (e.g., `"in North"` matches `region = 'North'`) and also prepare rich schema context for future RAG/LLM prompting.

---

## Section C: Text-to-SQL Generation

**17. Which SQL operations does TalkToData V1 support?**
`SELECT`, `INSERT`, `UPDATE`, `DELETE`, `WHERE` filters, aggregations (`SUM`, `AVG`, `MIN`, `MAX`, `COUNT`), `GROUP BY`, `ORDER BY`, and `LIMIT` / `TOP N`.

**18. Are query results ever hardcoded?**
No. Every query generates SQL dynamically from the uploaded dataset's actual SQLite schema and executes it live against SQLite.

**19. How does the rule-based engine detect aggregations?**
It matches keyword patterns: `average/avg/mean` → `AVG`, `total/sum/overall` → `SUM`, `maximum/highest/largest` → `MAX`, `minimum/lowest/smallest` → `MIN`, and `count/how many/number of` → `COUNT`.

**20. How does `GROUP BY` work for a question like "Show total revenue by region"?**
It detects `by region` as the grouping column, selects `revenue` as the numeric metric, identifies `SUM` from `total`, builds `SELECT "region", ROUND(SUM("revenue"), 2) AS "sum_revenue" FROM "sales" GROUP BY "region" ORDER BY "sum_revenue" DESC;`.

**21. How are `TOP N` queries handled?**
Patterns like `top 5` set `LIMIT 5` and `ORDER BY <numeric_col> DESC`, while `bottom 5` sets `ORDER BY <numeric_col> ASC LIMIT 5`.

**22. How does the engine handle "Show employees earning above 50000"?**
It detects the numeric comparison `above 50000`, infers the `salary` column via its hint rule (or exact column match), and emits `WHERE "salary" > ?` with bound parameter `(50000,)`.

**23. Why does `INSERT` require `column=value` pairs in V1?**
Structured `key=value` input guarantees unambiguous column mapping and strict type validation before inserting into SQLite, preventing silent misplacement of data.

**24. Why does `DELETE` reject commands without a `WHERE` clause?**
As a safety guard against accidental table wipes, `text_to_sql.py` requires an explicit `WHERE` filter on natural-language delete commands.

**25. What are the main limitations of a rule-based Text-to-SQL engine?**
It struggles with unexpected phrasing, complex multi-table `JOIN`s, nested subqueries, and ambiguous synonyms that do not match defined rules or column names.

---

## Section D: SQL Security, Validation & Execution

**26. Why is checking SQL keywords with regex/string search not enough?**
Keyword checks are easy to bypass using comments, casing, subqueries, whitespace, or multiple semicolon-separated statements, and can produce false positives on legitimate column or string values.

**27. How does SQLGlot improve SQL validation?**
SQLGlot parses the query into a formal Abstract Syntax Tree (AST) for the SQLite dialect. We verify the root node type, ensure exactly one statement exists, walk every child node to block forbidden constructs/functions, and check tables/columns against the real schema.

**28. Which SQL statement types are blocked?**
`DROP`, `ALTER`, `CREATE`, `PRAGMA`, `ATTACH`, `DETACH`, `VACUUM`, `TRANSACTION`, `COMMIT`, `ROLLBACK`, `GRANT`, `REVOKE`, `MERGE`, `REPLACE`, `TRUNCATE`, system table access (`sqlite_*`), and multiple statements in one input.

**29. Which dangerous SQLite functions are blocked?**
`load_extension`, `fts3_tokenizer`, `writefile`, and `readfile`.

**30. What are parameterized queries and why are they critical?**
Parameterized queries separate SQL structure from user values using `?` placeholders. SQLite treats bound values strictly as data, preventing SQL injection attacks.

**31. What happens when a user submits an `INSERT`, `UPDATE`, or `DELETE` query?**
`query_executor.py` does NOT execute it automatically. It validates the SQL, previews affected rows (for `UPDATE`/`DELETE`), shows the SQL, parameters, and warnings, and waits for the user to click **Confirm and run**.

**32. Can a `DROP TABLE` statement execute if `confirmed=True` is passed?**
No. `QueryExecutor.execute()` always calls `SQLValidator.validate()` first, so forbidden statements are blocked regardless of confirmation.

**33. What if an `UPDATE` statement has no `WHERE` clause in Direct SQL mode?**
The validator flags `has_where_clause = False` and attaches a clear warning that all rows will be modified, and the confirmation gate still requires explicit approval.

**34. How do transactions protect data integrity?**
`DatabaseManager.connect()` wraps every operation in a SQLite transaction that commits only if execution succeeds and automatically rolls back if an error occurs.

---

## Section E: Visualization, Testing & Portability

**35. How does `result_visualizer.py` pick a chart type?**
Single scalar results display as KPIs; category + numeric results render as Plotly bar charts; two numeric columns render as scatter plots; single numeric columns with multiple rows render as histograms.

**36. How do you run the automated test suite?**
Run `python scripts/run_tests.py`. It invokes Pytest across all test files, prints PASS/FAIL status, and exits with a nonzero return code if any test fails.

**37. What do your automated tests cover?**
CSV parsing and type inference, duplicate headers and missing values, dynamic SQL generation across CRUD and analytics, SQLGlot blocking of unsafe/multi-statement queries, confirmation gates, affected-row previews, and full CSV-to-SQL-to-Plotly integration.

**38. How is the project kept portable between Windows, Linux, and macOS?**
All file paths use `pathlib.Path` relative to the project root, temporary databases and `.venv` are excluded via `.gitignore`, and separate automatic scripts (`setup_windows.bat`, `setup_linux_mac.sh`, `run_windows.bat`, `run_linux_mac.sh`) manage environment creation and launching.

**39. Why are `.venv` and `.db` files excluded from the ZIP?**
Virtual environments contain OS-specific binaries and are very large; runtime SQLite databases should be generated cleanly on the target machine.

---

## Section F: Phase 2 Research Architecture (Planned Future Work)

**40. What is LoRA fine-tuning and why is it planned?**
LoRA (Low-Rank Adaptation) fine-tunes small adapter matrices attached to a frozen LLM like Llama 3 or Mistral. It lowers memory and training cost while specializing the model for accurate Text-to-SQL generation.

**41. What is RAG and why does Text-to-SQL benefit from it?**
Retrieval-Augmented Generation retrieves only the most relevant tables, column descriptions, and few-shot SQL examples for a question before prompting the LLM. This shrinks prompt size and reduces schema hallucinations.

**42. Why use ChromaDB or FAISS in Phase 2?**
They store vector embeddings of database schemas and example queries so semantic similarity search can find relevant columns even when the user uses synonyms.

**43. What are the Spider and WikiSQL benchmarks?**
WikiSQL tests single-table Text-to-SQL queries, while Spider tests complex cross-domain, multi-table queries with `JOIN`s, `GROUP BY`, `HAVING`, and nested subqueries.

**44. Explain Execution Accuracy (EX) vs. Exact-Match Accuracy (EM).**
EM compares the generated SQL syntax structure against the reference query. EX runs both queries on SQLite and compares actual returned result sets (two differently written queries can still produce the same correct answer).

**45. How will Phase-2 modules plug into your existing codebase?**
They will implement the abstract base classes in `modules/future_interfaces.py` (`BaseTextToSQLModel`, `BaseSchemaRetriever`, `BaseVectorStore`, `BaseBenchmarkEvaluator`). The existing SQLGlot validator, confirmation-gated executor, and Streamlit UI remain completely intact.
