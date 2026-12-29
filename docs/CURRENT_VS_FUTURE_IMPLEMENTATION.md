# Current vs. Future Implementation

This matrix clearly separates what is **genuinely implemented and working** in TalkToData Basic Prototype V1 from what is **planned for future Phase-2 research**.

| Feature / Component | Basic Prototype V1 (Implemented Now) | Future Phase 2 (Planned, NOT Yet Implemented) |
| --- | --- | --- |
| **Frontend Interface** | Streamlit app (`app.py`) with responsive layout, file upload, tabs, KPI cards, preview, history | Enhanced multi-dataset workspace, persistent saved dashboards, collaborative sharing |
| **Data Ingestion** | Pandas CSV parser with encoding fallback, type inference (`INTEGER`/`REAL`/`TEXT`), missing-value & duplicate-header handling | Excel/Parquet/JSON connectors, multi-file CSV merging, automatic foreign-key discovery |
| **Database Layer** | Local embedded SQLite via Python `sqlite3` (`database/connection.py`) | Optional read-only adapters for PostgreSQL / MySQL / DuckDB while retaining SQLite mode |
| **Schema Extraction** | Live `PRAGMA table_info`, row/null/distinct counts, sample values (`schema_extractor.py`) | Semantic column descriptions, relationship graphs, vector-indexed schema catalogs |
| **Text-to-SQL Engine** | Deterministic rule-based engine (`text_to_sql.py`) supporting `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `WHERE`, aggregates, `GROUP BY`, `ORDER BY`, `LIMIT` / `TOP N` | Open-source LLM (Llama 3 / Mistral) fine-tuned with **LoRA / QLoRA** for open-ended queries, JOINs, and nested SQL |
| **Schema Retrieval (RAG)** | Simple token/substring & singular/plural column matching on the active table | Embedding-based **RAG** retriever pulling top-k tables & few-shot SQL examples from large schemas |
| **Vector Database** | Not used (not needed for rule-based single-table lookup) | **ChromaDB** or **FAISS** local vector store (interface ready in `future_interfaces.py`) |
| **SQL Validation** | Full **SQLGlot AST** allowlist, multi-statement block, forbidden node/function check, schema & parameter count check | Same AST validator retained as safety guardrail around LLM outputs, plus semantic consistency checks |
| **Write Safety (CRUD)** | Parameterized queries (`?`), affected-row preview, mandatory explicit confirmation button | Same confirmation gate plus optional undo/audit rollback log |
| **Visualization** | Automatic Plotly Express charts (bar, scatter, histogram) + KPI display | Natural-language chart customization & multi-series dashboard builder |
| **Automated Testing** | Pytest unit & integration tests + `scripts/run_tests.py` + `scripts/self_check.py` | Additional **Spider** and **WikiSQL** benchmark evaluation harness measuring **EX** and **EM** accuracy |
| **Hardware / API Needs** | CPU-only, zero API keys, works completely offline after `pip install` | Local GPU (recommended for LoRA training/inference) or quantized CPU inference |

---

## Honest Engineering Statement
TalkToData V1 **does not** contain any LLM API calls, LoRA adapters, embedding pipelines, vector databases, or Spider/WikiSQL benchmark scores. Only deterministic rule-based SQL generation, AST validation, SQLite execution, Plotly visualization, and automated testing are implemented in this release.
