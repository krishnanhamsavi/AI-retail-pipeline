# PipelineGuard — Autonomous Self-Healing Data Pipeline

A data engineering pipeline that uses Claude AI to automatically detect, diagnose, and fix schema failures, then opens a GitHub PR with the solution.

## 1. What it does
PipelineGuard acts as a robust ingestion layer that constantly monitors incoming data structures against expectations. When schema drift or structural failures occur, it halts standard execution to prevent data corruption. An AI agent is then instantiated to review the context, craft a programmatic Python patch, and rigorously evaluate it in an isolated staging space. Finally, successfully healed data gets ingested, and the solution is documented and proposed to the engineering team via an automated GitHub pull request.

## 2. Architecture Overview
The system consists of six main pillars: Main Pipeline (`pipeline.py`), Schema Validator (`schema_validator.py`), Error Capturer (`error_capture.py`), AI Agent (`agent.py`), Local Vector Store (`vector_store.py`), and the GitHub PR Creator (`github_pr.py`). Staging logic enforces sandbox execution via `staging.py`, all observable from `app.py`.

## 3. Self-healing Workflow
1. **Ingestion Attempt:** `pipeline.py` attempts to validate incoming JSON files using `schema_validator.py`.
2. **Context Capture:** If drift (renamed, mismatched types, missing constraints) is found, `error_capture.py` persists an intricate contextual trace.
3. **Memory Retrieval:** The Agent searches `vector_store.py` (ChromaDB) for identical past errors.
4. **Patch Generation:** Anthropic Claude (via `agent.py`) formulates a Python patch leveraging few-shot memory.
5. **Sandboxed Staging:** `staging.py` runs the patch dynamically enforcing safety limits and 10-second thread timeouts. 
6. **PR & Persistence:** On staging success, `github_pr.py` commits to a fresh branch while memory is updated for the future.

## 4. Setup Instructions
1. Clone the repository and navigate to the project directory.
2. Set up a virtual environment: `python -m venv venv && source venv/bin/activate` (or `venv\Scripts\activate` on Windows).
3. Install packages: `pip install -r requirements.txt`.
4. Duplicate `.env.example` to `.env` and fill in `ANTHROPIC_API_KEY`, `GITHUB_TOKEN`, and `GITHUB_REPO`.
5. ChromaDB operates locally inside `.chromadb/`. No cloud setup is needed!

## 5. Running the Demo vs Real Data
To execute the isolated demo loop simulating failures: `python simulator.py`.
To run the actual interactive dashboard and manage real runs: `streamlit run app.py`. 

## 6. The Vector Store — Learning From Past Fixes
PipelineGuard maintains an embedded local persistence layer mapping historical column errors to successful fixes via ChromaDB. Once an issue is solved by Claude, its error profile embeds as a vector, ensuring future, similar drifts are remediated directly from validated structural memory patterns, increasing success probability and reducing token utilization natively.

## 7. Safety Considerations
Using `exec()` inherently implies execution risk. To enforce data and system safety, `staging.py` conducts AST-level parses stripping all imports. Exec operates in a constrained namespace restricted solely to native built-ins avoiding local I/O side effects. Generated code requires PR oversight.

## 8. Tech Stack
| Component | Tech |
| :--- | :--- |
| **Agent Core** | Anthropic Claude Sonnet 4.6 |
| **Vector Store** | ChromaDB, Sentence-Transformers |
| **Database** | SQLite3 (Production & Staging) |
| **Version Control** | PyGithub |
| **UI / Monitor** | Streamlit, Plotly, Pandas |

## 9. What makes this different
1. **Real Agent Loop:** Utilizes dynamic recursive prompt loops relying exclusively on localized sandbox results. 
2. **Vector Memory:** Does not just solve a problem once; remembers and provides the solution context indefinitely.
3. **Staging Safety:** Code generation never deploys into production unconditionally without an automated staging constraint validation. 
4. **DevOps Integration:** Embraces standard Git workflows by surfacing automated commits as reviewable Pull Requests seamlessly.

## 10. Example failures this system heals automatically
1. **Renamed Columns:** Detects sequence mapping similarities (e.g., `date_of_order` instead of `order_date`) mapping them back.
2. **Missing Columns:** Accommodates absent schema dependencies by adding valid NULL/Default placements cleanly.
3. **Type Mutations:** Converts aggressive string type inferences ("3 units") back to rigid expected types (`int(3)`).
4. **Invalid Enumerations:** Corrects unregistered domain statuses dynamically. 
5. **Null Restraints:** Detects critical blank spaces filtering or adapting before DB ingestion.