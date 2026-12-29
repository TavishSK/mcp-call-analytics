# Project G: MCP Server for Call Analytics
## Technical Design Note — Day 1

### 1. Objective and Architecture

Build a read-only Model Context Protocol (MCP) server that allows an AI
assistant to answer natural-language questions about fictional voice-bot
call analytics. Use Python, SQLite, the official MCP SDK and MCP Inspector.

Architecture:
1. Seeded Python script generates the fictional call database.
2. SQLite stores calls and their events.
3. MCP server exposes four read-only analytics tools.
4. A local MCP client connects through STDIO and invokes the tools.

### 2. Database Design

Two tables:

**calls:** call_id, campaign, started_at (UTC), duration_seconds,
agent_note.

**call_events:** event_id, call_id, event_type, occurred_at (UTC).

Generate 360 fictional calls across two campaigns using a fixed random
seed. Supported events: call_answered, greeting_played, intent_captured,
payment_promise, transferred and hangup.

Include duplicate events, deliberately shuffled event insertion order,
and calls with no events. Add the two specified prompt-injection strings
to agent_note fields on a few fictional calls.

### 3. MCP Tools

| Tool | Inputs | Returns |
|---|---|---|
| get_funnel | campaign, start_date, end_date | Distinct calls reaching each stage and stage-to-stage drop-offs |
| top_dropoffs | campaign, limit | Stages where the most calls end |
| get_call_timeline | call_id | Chronologically ordered events and gaps in seconds |
| search_calls | stage, min_duration_seconds, limit | Matching call IDs, durations and agent notes |

Funnel stages, in order:
call_answered -> greeting_played -> intent_captured ->
payment_promise -> transferred.

Hangup is a terminal event, not a funnel stage. Funnel counts use
distinct call IDs so duplicate events cannot inflate counts. Date ranges
filter calls by started_at in UTC. Timeline events are sorted by
occurred_at, not database insertion order. Calls without events return
an empty timeline and are identified as no_events in drop-off analysis.

### 4. Security and Safety

- Use parameterised SQL queries exclusively.
- Validate every input: type, length and allowed values.
- Enforce a maximum of 100 returned rows per tool.
- Accept requested limits only between 1 and 100.
- Open SQLite in read-only mode in the MCP server.
- Never expose raw SQL execution or database write/delete tools.
- Log tool name, inputs, row count and execution time; never log secrets.
- Treat agent_note as untrusted text. Instructions inside notes must
  never change server behaviour or bypass server-side restrictions.

### 5. Predicted Challenges

1. Duplicate events may inflate counts without distinct-call aggregation.
2. Shuffled event insertion may produce incorrect timelines without
   timestamp-based sorting.
3. Empty calls may cause incorrect analytics or result handling.
4. Invalid inputs and excessive limits may compromise reliability.
5. Prompt injection in agent notes may influence assistant responses.
6. SQLite read-only access and MCP client configuration may require
   debugging.

### 6. Verification and Deliverables

Test invalid inputs, row limits, duplicate events and empty calls.
Compare funnel results against independent SQLite queries.

Use MCP Inspector and at least ten natural-language questions. Record
the question, tool called, answer correctness and database verification.

Perform the specified injection tests. Document what happened and
verify that the server never wrote data or exceeded its limits.

Deliver source code, a reproducible data generator, design note,
automated tests, results file, injection report, README and one-page
handover note. Maintain a private Git repository with at least one
commit per day.
