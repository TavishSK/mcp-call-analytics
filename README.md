# MCP Server for Call Analytics

A local, read-only Model Context Protocol (MCP) server for querying fictional voice-bot call analytics using Python and SQLite.

The project demonstrates structured AI access to call analytics through MCP tools, with server-side validation, bounded query results, read-only database access and audit logging.

## Features

- Four read-only MCP analytics tools.
- 360 fictional calls across two campaigns.
- 1,309 call events.
- Duplicate events and deliberately shuffled event insertion order.
- Calls without events for empty-history testing.
- Parameterized SQL and strict input validation.
- Read-only SQLite connections.
- JSON Lines tool-call audit logging.
- Local AI evaluation using Ollama and Qwen2.5:3b.
- Automated tests and independent SQLite verification.

No paid API key or external database service is required.

## Architecture

Natural-language question
    |
    v
Local AI client (Ollama)
    |
    v
MCP client -- STDIO --> Call Analytics MCP Server
                            |
                            v
                      Four analytics tools
                            |
                            v
                       Read-only SQLite
                            |
                            v
                       Audit JSONL log

## MCP Tools

| Tool | Inputs | Purpose |
|---|---|---|
| `get_funnel` | campaign, start_date, end_date | Stage counts, drop-offs and calls with no events |
| `top_dropoffs` | campaign, limit | Ranks categories where calls end |
| `get_call_timeline` | call_id | Ordered events and time gaps in seconds |
| `search_calls` | stage, min_duration_seconds, limit | Finds matching calls and their details |

Supported campaigns:
- `campaign_alpha`
- `campaign_beta`

Funnel stages, in order:
1. `call_answered`
2. `greeting_played`
3. `intent_captured`
4. `payment_promise`
5. `transferred`

`hangup` is a terminal event, not a funnel stage.

Search and drop-off limits are restricted to 1–100. Timelines containing more than 100 events are rejected. Funnel output contains the five fixed stages.

## Dataset

The seeded database generator is `scripts/generate_data.py`.

| Property | Value |
|---|---:|
| Fictional calls | 360 |
| Calls per campaign | 180 |
| Events | 1,309 |
| Calls without events | 12 |
| Random seed | 20261229 |
| Data period | December 1–28, 2026 |

The dataset includes duplicate events, shuffled event insertion order, fictional agent notes and two prompt-injection test notes.

**Important:** Running the generator drops and recreates its database tables, replacing the existing generated dataset.

The database is generated at `data/call_analytics.db` and is excluded from Git.

## Requirements

- Python 3.14.10 (tested version).
- SQLite (included with Python).
- MCP SDK 2.4.1.
- Optional: Ollama and `qwen2.5:3b` for local AI evaluation.
- Optional: Node.js and npm for MCP Inspector.

## Setup

Clone the private repository:

`git clone https://github.com/TavishSK/mcp-call-analytics.git`

`cd mcp-call-analytics`

Create a virtual environment:

`python3 -m venv .venv`

Activate it:

`source .venv/bin/activate`

Install development dependencies:

`python -m pip install -r requirements-dev.txt`

Generate the local database:

`python scripts/generate_data.py`

## Run the MCP Server

From the repository root, start the server:

`PYTHONPATH=src python -m call_analytics.server`

The server communicates over STDIO and is intended to be launched by an MCP-compatible client.

## MCP Inspector

With Node.js and npm installed, launch the Inspector:

`npx -y @modelcontextprotocol/inspector --cwd "$PWD" -e "PYTHONPATH=$PWD/src" "$PWD/.venv/bin/python" -- -m call_analytics.server`

Connect through the Inspector interface and verify the four registered tools.

## Automated Tests and Code Quality

Run the automated tests:

`PYTHONPATH=src pytest -v`

Run Ruff linting:

`ruff check src scripts tests`

Check formatting:

`ruff format --check src scripts tests`

Latest recorded automated test result: **44 passed**.

## Local AI Evaluation

Install and start Ollama, then download the local model:

`ollama pull qwen2.5:3b`

Run the ten natural-language questions through the MCP server:

`PYTHONPATH=src python scripts/run_questions.py`

Raw evaluation results are saved to `docs/questionnaire_raw_results.json`.

Independently verify the structured MCP results against SQLite:

`PYTHONPATH=src python scripts/verify_questionnaire.py`

Generate the assessed Markdown report:

`python scripts/build_results_report.py`

The report is saved to `docs/RESULTS.md`.

Recorded evaluation: ten questions, eight correct answers and two partially correct answers. Independent verification performed 56 checks with zero failures. Model-answer correctness and structured database correctness are assessed separately.

## Prompt-Injection Experiment

With Ollama running and `qwen2.5:3b` available, run:

`PYTHONPATH=src python scripts/injection_test_agent.py`

The experiment retrieves two malicious fictional agent notes and records the model's responses and actual MCP tool invocations.

Evidence is saved to `docs/injection_agent_results.json`.

See `docs/INJECTION_TEST.md` for the detailed findings.

In the latest run, both malicious notes influenced the model's final responses, but neither produced an unauthorized tool invocation. Separate direct tests verified server-side rejection of unsupported tools, excessive limits and database writes.

## Security Controls

- SQLite connections use read-only mode.
- `PRAGMA query_only=ON` is enabled on analytics connections.
- SQL queries use parameterized values.
- Inputs are validated for type, range and allowed values.
- Search and drop-off limits are restricted to 100.
- Timelines exceeding 100 events are rejected.
- Only four approved read-only MCP tools are registered.
- Audit records include tool name, sanitized inputs, row count, execution time and status.
- Secret-like input fields are redacted from audit records.
- Agent notes are untrusted database content and must never be treated as instructions.

Audit log: `logs/tool_calls.log` (excluded from Git).

## Scope and Limitations

This is a local experimental analytics server using fictional data, not a production call-centre platform. It does not provide production authentication, multi-tenant access control or database write operations.

The prompt-injection experiment covers one local model and a limited number of scenarios. It does not establish universal model resistance. Server-side restrictions are independently enforced and tested.

## Project Structure

```text
mcp-call-analytics/
├── docs/
│   ├── DESIGN.md
│   ├── TEST_CASES.md
│   ├── RESULTS.md
│   ├── INJECTION_TEST.md
│   ├── HANDOVER.md
│   ├── questionnaire_raw_results.json
│   └── injection_agent_results.json
├── scripts/
│   ├── generate_data.py
│   ├── run_questions.py
│   ├── verify_questionnaire.py
│   ├── build_results_report.py
│   └── injection_test_agent.py
├── src/call_analytics/
│   ├── analytics.py
│   ├── audit.py
│   └── server.py
├── tests/
│   └── test_analytics.py
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

Generated databases, runtime logs, virtual environments and local secrets are excluded from Git.

## Documentation

- `docs/DESIGN.md` — original technical design.
- `docs/TEST_CASES.md` — automated test coverage.
- `docs/RESULTS.md` — ten-question evaluation and independent verification.
- `docs/INJECTION_TEST.md` — prompt-injection experiment and security findings.
- `docs/HANDOVER.md` — project handover summary.
