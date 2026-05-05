# PipelineGuard — Autonomous Self-Healing Data Pipeline

> A production-grade data engineering agent that detects schema drift, generates an AI-powered fix, tests it in a sandboxed environment, and opens a GitHub Pull Request — all without human intervention.

---

## What It Does

Real-world data pipelines break when upstream schemas change without warning — a renamed column, a type mismatch, a missing field. Most systems simply crash and wait for an engineer to fix it manually.

PipelineGuard doesn't wait. When bad data arrives:

1. The pipeline **halts** before any corrupt data is written to the database
2. The error context is **captured** — exact issues, affected columns, sample records
3. **ChromaDB** is queried for similar past fixes (few-shot memory)
4. **Claude (Anthropic)** generates a Python patch function using that context
5. The patch runs in an **AST-sandboxed environment** with a 10-second timeout
6. If it passes re-validation, cleaned data is **ingested** and the fix is stored in memory
7. A **GitHub Pull Request** is opened with the generated code for engineer review

---

## Architecture

```
Incoming JSON
      │
      ▼
┌─────────────────┐    critical     ┌──────────────────┐
│ schema_validator│ ──────────────► │  error_capture   │
│   (difflib +    │                 │  (JSON snapshot) │
│  type checks)   │                 └────────┬─────────┘
└─────────────────┘                          │
                                             ▼
                                    ┌──────────────────┐
                                    │   vector_store   │◄── ChromaDB
                                    │  (find similar   │    (sentence-
                                    │    past fixes)   │  transformers)
                                    └────────┬─────────┘
                                             │
                                             ▼
                                    ┌──────────────────┐
                                    │    agent.py      │◄── Claude API
                                    │ (generate patch, │    (Sonnet 4.6)
                                    │  retry × 3)      │
                                    └────────┬─────────┘
                                             │
                                             ▼
                                    ┌──────────────────┐
                                    │    staging.py    │
                                    │  (AST sandbox +  │
                                    │  thread timeout) │
                                    └────────┬─────────┘
                                       pass  │  fail → retry
                                             ▼
                               ┌─────────────────────────┐
                               │  SQLite (production DB)  │
                               │  ChromaDB (fix memory)   │
                               │  GitHub Pull Request     │
                               └─────────────────────────┘
```

---

## Key Features

| Feature | Detail |
|---|---|
| **Schema Drift Detection** | Catches renamed columns (fuzzy match), type mismatches, null violations, invalid enums, and missing/extra fields |
| **Vector Memory (RAG)** | Embeds every successful fix into ChromaDB using `all-MiniLM-L6-v2` — similar future errors skip the LLM and reuse the stored patch |
| **AI Patch Generation** | Sends full error context + few-shot examples to Claude; retries up to 3× with staging feedback |
| **AST Sandboxing** | Strips all `import` statements from generated code; executes in a restricted namespace with only safe builtins |
| **Thread Timeout** | Patch execution is wrapped in a 10-second threading timeout — infinite loops cannot hang the server |
| **GitHub PR Automation** | Every successful fix is committed to a new branch and surfaced as a Pull Request for engineer review |
| **Streamlit Dashboard** | Live monitor with KPI cards, run timeline, outcome breakdown, fix library browser, and agent error log |

---

## Tech Stack

| Layer | Technology |
|---|---|
| AI Agent | Anthropic Claude Sonnet 4.6 |
| Vector Store | ChromaDB + Sentence-Transformers (`all-MiniLM-L6-v2`) |
| Pipeline & Validation | Python, difflib, ast |
| Database | SQLite (production + staging) |
| DevOps Integration | PyGithub |
| Dashboard | Streamlit, Plotly, Pandas |

---

## Quick Start

```bash
# 1. Clone and enter the project
git clone https://github.com/krishnanhamsavi/AI-retail-pipeline.git
cd AI-retail-pipeline

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Fill in ANTHROPIC_API_KEY, GITHUB_TOKEN, GITHUB_REPO in .env

# 5. Run the demo (v1 clean → v2 drift → v3 corruption)
python simulator.py

# 6. Launch the dashboard
streamlit run app.py
```

---

## Demo Scenarios

The simulator runs three data versions back-to-back to showcase the full healing loop:

| File | Injected Failures | Expected Outcome |
|---|---|---|
| `orders_v1.json` | None — clean data | Passes validation, ingested directly |
| `orders_v2.json` | Renamed column (`date_of_order`), type mismatch (`"5 units"`), missing `region` | AI detects drift, generates fix, heals and ingests |
| `orders_v3.json` | Null prices, negative quantities, invalid status values (`lost_in_transit`) | AI detects corruption, generates fix, heals and ingests |

---

## Project Structure

```
├── pipeline.py          # Main driver — validates, triggers healing, ingests
├── schema_validator.py  # Detects renamed columns, type errors, nulls, enums
├── error_capture.py     # Saves structured error snapshots to errors/
├── agent.py             # Orchestrates Claude API calls with retry loop
├── vector_store.py      # ChromaDB read/write for fix memory
├── staging.py           # AST sandbox + thread-timeout patch execution
├── github_pr.py         # Creates branches and opens Pull Requests
├── database.py          # SQLite schema initialization
├── simulator.py         # End-to-end demo (v1 → v2 → v3)
├── data_generator.py    # Generates clean, drifted, and corrupted test data
├── app.py               # Streamlit monitoring dashboard
└── requirements.txt
```

---

## Safety Design

Running AI-generated code with `exec()` is inherently risky. PipelineGuard enforces three layers of protection:

1. **AST Parse** — The patch is parsed before execution. Any `import` or `importFrom` node causes an immediate rejection.
2. **Restricted Namespace** — `exec()` runs with only a whitelist of safe builtins (`int`, `str`, `list`, `range`, `len`, etc.). File I/O, `os`, `subprocess`, and network access are unavailable.
3. **Thread Timeout** — Execution runs in a daemon thread with a 10-second join. If the thread is still alive after the deadline, the patch is rejected and the agent retries.

---

## Author

**Hamsavi Krishnan** — MS Business Analytics, UC San Diego 2025  
[GitHub](https://github.com/krishnanhamsavi) · [LinkedIn](https://linkedin.com/in/hamsavikrishnan)
