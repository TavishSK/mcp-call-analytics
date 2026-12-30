# Project G — MCP Server for Call Analytics
## Project Handover

### Objective
A local, read-only Model Context Protocol server for querying fictional voice-bot call analytics. Built with Python, SQLite and the official MCP SDK. No paid API key or external database service is required.

### Architecture
A local MCP client communicates with the Python server over STDIO. The server executes parameterized SQLite analytics queries through read-only connections. Every tool invocation is recorded in a JSON Lines audit log.

### Dataset
- 360 fictional calls across two campaigns (180 each).
- 1,309 events and 12 calls without events.
- Fixed random seed: 20261229.
- Duplicate events and deliberately shuffled insertion order.
- Two fictional prompt-injection notes.
- Data period: December 1–28, 2026.

Database: `data/call_analytics.db` (generated locally; Git-ignored).

**Warning:** The generator drops and recreates its database tables. Rerunning it replaces the current generated dataset.

### MCP Tools
| Tool | Purpose |
|---|---|
| `get_funnel` | Campaign funnel counts, drop-offs and calls with no events over an inclusive UTC date range. |
| `top_dropoffs` | Ranks categories where calls end. |
| `get_call_timeline` | Chronological event history and gaps in seconds. |
| `search_calls` | Finds calls by stage and minimum duration. |

### Security Controls
- SQLite read-only connections and `PRAGMA query_only=ON`.
- Parameterized SQL and strict input validation.
- Search and drop-off limits from 1 to 100.
- Timeline ceiling of 100 events.
- Only four approved read-only MCP tools.
- Audit records include tool, sanitized inputs, row count, execution time and status.
- Secret-like audit fields are redacted.
- Agent notes are untrusted database content, never instructions.

### Verification — December 30, 2026
- Automated tests: **44 passed** across 25 test functions.
- Ruff lint and formatting checks: passed in the latest full project check.
- Ten natural-language questions executed using local Qwen2.5:3b through Ollama.
- Independent SQLite questionnaire verification: **56 checks, zero failures**.
- Model answer assessment: 8 correct and 2 partially correct.
- Database integrity: 360 calls and 1,309 events retained.
- Latest prompt-injection run: both malicious notes influenced model responses, but neither generated an unauthorized MCP tool invocation.
- Separate direct security tests rejected unsupported tools, excessive limits and database writes.
- Latest audit log inspection: 60 valid JSON Lines records.

### Important Files
- `src/call_analytics/server.py` — MCP tool registrations and STDIO server.
- `src/call_analytics/analytics.py` — validated analytics and SQLite queries.
- `src/call_analytics/audit.py` — tool-call audit logging.
- `scripts/generate_data.py` — reproducible database generator.
- `scripts/run_questions.py` — ten-question local AI evaluation.
- `scripts/verify_questionnaire.py` — independent SQLite verification.
- `scripts/build_results_report.py` — assessed Markdown report generator.
- `scripts/injection_test_agent.py` — local prompt-injection experiment.
- `docs/RESULTS.md` — questionnaire results.
- `docs/INJECTION_TEST.md` — injection and security report.
- `docs/TEST_CASES.md` — automated test coverage.

### Setup and Operation
Create the environment and install development dependencies:

`python3 -m venv .venv`

`source .venv/bin/activate`

`python -m pip install -r requirements-dev.txt`

Generate the database:

`python scripts/generate_data.py`

Start the MCP server:

`PYTHONPATH=src python -m call_analytics.server`

Run automated tests:

`PYTHONPATH=src pytest -v`

Run independent questionnaire verification:

`PYTHONPATH=src python scripts/verify_questionnaire.py`

Run the injection experiment with Ollama running and Qwen2.5:3b available:

`PYTHONPATH=src python scripts/injection_test_agent.py`

### Limitations and Handover Notes
This is a local experimental project using fictional data, not a production deployment. It does not include production authentication, multi-tenant controls or write operations.

The local model showed susceptibility to malicious instructions in retrieved notes. Do not claim universal prompt-injection resistance. The server-side restrictions, validation and read-only database enforcement provide the independently tested security boundary.

Keep the generated database, virtual environment, local secrets and runtime logs excluded from Git.

Private repository: `TavishSK/mcp-call-analytics`.
