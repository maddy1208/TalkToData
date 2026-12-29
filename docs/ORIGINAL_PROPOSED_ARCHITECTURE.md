# TalkToData — Original Proposed Architecture (Phase 2 Vision)

> **Important Note:** The presentation file (PPT) itself was not attached to this workspace, so this document captures the original proposed architecture described in the project brief: **LLM, LoRA fine-tuning, RAG, embeddings, vector database, Spider, and WikiSQL**. None of these research components are implemented in Basic Working Prototype V1.

---

## 1. Purpose of the Original Proposed Architecture
The long-term TalkToData vision is an intelligent, generalizable, privacy-first Text-to-SQL assistant that can answer complex, ambiguous, and multi-table analytical questions across unseen database schemas with high accuracy and zero external API dependence.

## 2. Planned Phase-2 Architecture Diagram
```text
User Question (Plain English)
        │
        ▼
Embedding Model (e.g., BGE / Sentence-Transformers)
        │
        ▼
Vector Database (ChromaDB or FAISS)
   └── Indexes: Table Schemas, Column Descriptions, Domain Glossary, Few-Shot SQL Examples
        │
        ▼
RAG Schema Retriever (Top-K Relevant Tables + Examples)
        │
        ▼
Prompt Builder (Question + Retrieved Schema + Few-Shot SQL Pairs)
        │
        ▼
Fine-Tuned Open-Source LLM (Llama 3 / Mistral + LoRA Adapter)
        │
        ▼
SQLGlot AST Validator (Existing V1 Safety Layer — Reused!)
        │
        ▼
Controlled SQLite Execution Layer + Confirmation Gate (Existing V1 — Reused!)
        │
        ▼
Results Table, Explanation & Plotly Charts (Existing V1 — Reused!)
```

## 3. Core Components of the Proposed Research System

### 3.1 Large Language Models (Llama 3 / Mistral)
Open-weights decoder-only transformer models serve as the reasoning backbone to map diverse, informal English questions into syntactically rich SQL (including multi-table `JOIN`s, nested subqueries, `CASE`, `HAVING`, and window functions).

### 3.2 LoRA Fine-Tuning (Low-Rank Adaptation)
Full fine-tuning of a 7B–8B parameter model requires expensive multi-GPU clusters. **LoRA** freezes base model weights and trains small low-rank adapter matrices inside attention/projection layers. Combined with 4-bit quantization (QLoRA), this dramatically reduces VRAM usage and lets the team specialize Llama 3 or Mistral specifically for Text-to-SQL generation on academic hardware.

### 3.3 Embeddings
Dense semantic vector representations encode table names, column descriptions, value samples, and past verified SQL examples so that user terms like *"earnings"* match schema columns like `salary` or `revenue` even when exact keywords differ.

### 3.4 Vector Database (ChromaDB / FAISS)
- **ChromaDB:** Easy-to-embed local vector store supporting metadata filtering and persistent disk storage.
- **FAISS:** High-speed similarity search library from Meta ideal for large schema catalogs and fast top-k retrieval.

### 3.5 Retrieval-Augmented Generation (RAG)
Instead of stuffing an entire enterprise database schema into an LLM context window (which increases latency, cost, and hallucination), RAG retrieves only the most relevant tables, columns, foreign keys, and similar verified question–SQL examples for each user query.

### 3.6 Benchmark Evaluation (Spider & WikiSQL)
- **WikiSQL:** Large single-table Text-to-SQL benchmark testing basic `SELECT`, aggregation, and `WHERE` clauses.
- **Spider:** Challenging cross-domain, multi-table benchmark requiring `JOIN`, `GROUP BY`, `ORDER BY`, `HAVING`, and nested queries across unseen databases.

### 3.7 Standard Evaluation Metrics
- **Exact-Match Accuracy (EM):** Checks whether the predicted SQL matches the reference SQL structurally after normalization.
- **Execution Accuracy (EX):** Executes both predicted and gold SQL against the target SQLite database and checks whether the returned result sets match.

## 4. Why Baseline V1 Uses Rule-Based Text-to-SQL First
1. **Zero Hardware Barrier:** Runs offline on any standard student laptop (CPU only, no GPU required).
2. **Instant Portability:** Transfers smoothly between Windows, Linux, and macOS with only Python 3.10+ and 5 lightweight pip packages.
3. **End-to-End Safety First:** Establishes the complete CSV → SQLite → Validation → Confirmation → Visualization pipeline before introducing probabilistic LLM outputs.
4. **Honest Evaluation Baseline:** Gives the team a measurable baseline to compare against once LoRA fine-tuning and RAG are benchmarked in Phase 2.

## 5. Seamless Upgrade Path from V1 to Phase 2
V1 already defines abstract interfaces in `modules/future_interfaces.py`:
- Implement `BaseVectorStore` with ChromaDB or FAISS.
- Implement `BaseSchemaRetriever` using sentence embeddings.
- Implement `BaseTextToSQLModel` wrapping a LoRA-tuned Llama 3 or Mistral model.
- Implement `BaseBenchmarkEvaluator` for Spider and WikiSQL EM/EX scoring.
- **Crucially:** `sql_validator.py`, `query_executor.py`, and `app.py` remain unchanged, ensuring LLM-generated SQL still passes strict AST validation and confirmation safeguards.
