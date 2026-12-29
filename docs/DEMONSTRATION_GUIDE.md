# TalkToData — Live Demonstration Guide (3–5 Minutes)

This step-by-step script uses **only genuinely implemented features** in Basic Working Prototype V1.

---

## Before the Demo (30 Seconds)
1. Launch TalkToData using `run_windows.bat` (Windows) or `./run_linux_mac.sh` (Linux/macOS).
2. Confirm the browser opens to `http://localhost:8501`.
3. Keep `tests/sample_sales.csv` and `tests/sample_employees.csv` handy.

---

## Minute 1: Honest Framing & Dataset Loading
- **Say:** *"TalkToData V1 is an offline, rule-based natural-language data analytics prototype. It runs locally on SQLite with zero API keys. LoRA fine-tuning and RAG are planned for Phase 2."*
- **Do:** Click **Sales CSV** in the sidebar.
- **Show:**
  - The KPI cards automatically update (`12 rows`, `6 columns`, `3 numeric fields`).
  - Expand **View detected schema** to show automatic `INTEGER`/`REAL`/`TEXT` detection, null counts, and distinct values.

---

## Minute 2: Analytical Queries & Visualization
- **Do:** Click the **Ask in Plain English** tab and run:
  1. `Show total revenue by region`
     - Point out the generated SQL (`SUM`, `GROUP BY`, `ORDER BY`).
     - Highlight the plain-English explanation and the interactive **Plotly bar chart**.
  2. `Find the top 5 products`
     - Point out `ORDER BY "revenue" DESC LIMIT 5`.
- **Do:** Switch to **Employees CSV** in the sidebar and run:
  3. `Find average salary`
     - Show the single scalar KPI result.
  4. `Show employees earning above 50000`
     - Point out the parameterized `WHERE "salary" > ?` and bound parameter `(50000,)`.

---

## Minute 3: Safe CRUD With Explicit Confirmation
- **Do:** Run an `INSERT` command:
  - `Insert employeeid=11, name='Maya', department='Engineering', location='North', salary=90000, experienceyears=6`
  - **Pause** and show the examiner that the database did **NOT** change yet. Point out the confirmation banner, generated SQL, and bound parameters.
  - Click **Confirm and run INSERT**. Show row count rise from `10` to `11`.
- **Do:** Run an `UPDATE` command:
  - `Update salary=96000 where name='Maya'`
  - Show the **affected records preview** before confirming. Click **Confirm and run UPDATE**.
- **Do:** Run a `DELETE` command:
  - `Delete record where name='Maya'`
  - Show the preview and cancel or confirm it cleanly to restore 10 rows.

---

## Minute 4: AST Security Validation & History
- **Do:** Open **Direct SQL (Validated)** tab and submit:
  - `DROP TABLE sample_employees;` → Show SQLGlot blocks it immediately.
  - `SELECT * FROM sample_employees; DROP TABLE sample_employees;` → Show multi-statement queries are blocked.
- **Do:** Open **Query History** tab to show every executed, confirmed, cancelled, and blocked query logged during the session.

---

## Minute 5: Automated Tests & Portability Wrap-Up
- **Do:** In a terminal inside the project folder, run:
  ```bash
  python scripts/run_tests.py
  ```
- **Say:** *"All modules are tested automatically with Pytest, and the project transfers between Windows, Linux, and macOS using relative paths and automatic setup scripts."*
