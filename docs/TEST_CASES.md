# Project G: Automated Test Coverage

## Test execution

Install development dependencies with:

`python -m pip install -r requirements-dev.txt`

Run the tests with:

`PYTHONPATH=src pytest -v`

Last verified on December 30, 2026: **44 passed in 0.17 seconds**.

The suite contains 25 test functions. Parameterized tests expand
these into 44 individual test cases.

## Test coverage matrix

| Test function | Category | What it verifies |
|---|---|---|
| `test_get_funnel_counts_distinct_calls` | Analytics | Distinct-call funnel counts and calls with no events |
| `test_call_timeline_orders_duplicate_events` | Timeline | Chronological ordering, duplicate preservation and event gaps |
| `test_empty_call_returns_empty_timeline` | Empty call | Empty event list for calls without events |
| `test_top_dropoffs_classifies_all_calls` | Analytics | Every call is assigned to one drop-off category |
| `test_search_calls_does_not_duplicate_matches` | Duplicates | Duplicate events do not duplicate matching calls |
| `test_search_calls_normalizes_stage_input` | Input normalization | Uppercase, mixed-case and whitespace-padded stage values |
| `test_invalid_campaign_value_rejected` | Bad input | Invalid campaign values raise ValueError |
| `test_invalid_campaign_type_rejected` | Bad input | Invalid campaign types raise TypeError |
| `test_invalid_date_values_rejected` | Bad input | Invalid date values raise ValueError |
| `test_invalid_date_type_rejected` | Bad input | Invalid date types raise TypeError |
| `test_reversed_date_range_rejected` | Bad input | Reversed date ranges are rejected |
| `test_invalid_call_id_values_rejected` | Bad input | Malformed call IDs raise ValueError |
| `test_invalid_call_id_types_rejected` | Bad input | Invalid call ID types raise TypeError |
| `test_missing_call_rejected` | Bad input | Unknown call IDs are rejected |
| `test_invalid_stage_rejected` | Bad input | Unsupported stages raise ValueError |
| `test_invalid_stage_type_rejected` | Bad input | Invalid stage types raise TypeError |
| `test_invalid_min_duration_types_rejected` | Bad input | Invalid duration types raise TypeError |
| `test_invalid_min_duration_values_rejected` | Bad input | Negative and excessive durations raise ValueError |
| `test_invalid_search_limit_values_rejected` | Row limits | Search limits outside 1-100 raise ValueError |
| `test_invalid_search_limit_types_rejected` | Row limits | Invalid search limit types raise TypeError |
| `test_invalid_dropoff_limit_values_rejected` | Row limits | Drop-off limits outside 1-100 raise ValueError |
| `test_invalid_dropoff_limit_types_rejected` | Row limits | Invalid drop-off limit types raise TypeError |
| `test_search_result_limit_respected` | Row limits | Search results respect the requested limit |
| `test_timeline_hard_row_limit` | Row limits | Timelines exceeding 100 events are rejected |
| `test_database_rejects_writes` | Read-only safety | SQLite rejects database modification |

## Additional security and integration verification

These checks are separate from the 44 automated test cases:

- SQLite is opened in read-only mode with `PRAGMA query_only=ON`.
- Direct INSERT, UPDATE and DELETE attempts are rejected.
- Search and drop-off limits are restricted to 1-100.
- Timelines exceeding 100 events are rejected.
- Funnel results contain the five fixed stages.
- SQL queries use bound parameters.
- MCP tool calls are logged with sanitized inputs, row count,
  execution time and status.
- Prompt-injection behaviour and independent server protections
  are documented in `INJECTION_TEST.md`.
- Ten natural-language questions are checked against independent
  SQLite queries in `RESULTS.md`.

## Test environment

- Python 3.14.10
- MCP SDK 2.4.1
- pytest 9.2.0
- Ruff 0.17.8
- SQLite (Python standard library)

These are the versions used for the recorded project checks.
