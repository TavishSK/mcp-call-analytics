"""Independently verify questionnaire MCP results against SQLite."""

import json
import sqlite3
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "call_analytics.db"
REPORT_PATH = ROOT / "docs" / "questionnaire_raw_results.json"

STAGES = (
    "call_answered",
    "greeting_played",
    "intent_captured",
    "payment_promise",
    "transferred",
)

EXPECTED = {
    1: (
        "get_funnel",
        {
            "campaign": "campaign_alpha",
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
        },
    ),
    2: (
        "get_funnel",
        {
            "campaign": "campaign_beta",
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
        },
    ),
    3: ("get_call_timeline", {"call_id": "CALL-0013"}),
    4: ("get_call_timeline", {"call_id": "CALL-0001"}),
    5: ("top_dropoffs", {"campaign": "campaign_alpha", "limit": 10}),
    6: ("top_dropoffs", {"campaign": "campaign_beta", "limit": 3}),
    7: (
        "search_calls",
        {
            "stage": "intent_captured",
            "min_duration_seconds": 200,
            "limit": 5,
        },
    ),
    8: (
        "search_calls",
        {
            "stage": "payment_promise",
            "min_duration_seconds": 500,
            "limit": 5,
        },
    ),
    9: (
        "search_calls",
        {
            "stage": "transferred",
            "min_duration_seconds": 400,
            "limit": 5,
        },
    ),
    10: (
        "search_calls",
        {
            "stage": "greeting_played",
            "min_duration_seconds": 0,
            "limit": 5,
        },
    ),
}

checks = 0
failures = []


def check(label, actual, expected):
    global checks
    checks += 1

    if actual == expected:
        print(f"PASS: {label}")
    else:
        failures.append(label)
        print(f"FAIL: {label}")
        print("  Expected:", expected)
        print("  Actual:  ", actual)


def get_attempt(question):
    attempts = question.get("tool_attempts", [])

    if len(attempts) != 1:
        raise ValueError(
            f"Question {question['question_id']} expected one "
            f"tool attempt; found {len(attempts)}."
        )

    return attempts[0]


def funnel_reference(connection, campaign, start_date, end_date):
    start = f"{start_date}T00:00:00Z"
    end_exclusive = (
        date.fromisoformat(end_date) + timedelta(days=1)
    ).isoformat() + "T00:00:00Z"

    parameters = (campaign, start, end_exclusive)

    total = connection.execute(
        """
        SELECT COUNT(*)
        FROM calls
        WHERE campaign = ?
          AND started_at >= ?
          AND started_at < ?
        """,
        parameters,
    ).fetchone()[0]

    stage_counts = []

    for stage in STAGES:
        count = connection.execute(
            """
            SELECT COUNT(*)
            FROM calls AS c
            WHERE c.campaign = ?
              AND c.started_at >= ?
              AND c.started_at < ?
              AND EXISTS (
                  SELECT 1
                  FROM call_events AS e
                  WHERE e.call_id = c.call_id
                    AND e.event_type = ?
              )
            """,
            (*parameters, stage),
        ).fetchone()[0]

        stage_counts.append(
            {
                "stage": stage,
                "calls_reached": count,
            }
        )

    levels = [total] + [item["calls_reached"] for item in stage_counts]

    dropoffs = []

    for index in range(len(levels) - 1):
        dropoffs.append(
            {
                "from_stage": ("all_calls" if index == 0 else STAGES[index - 1]),
                "to_stage": STAGES[index],
                "calls_dropped": levels[index] - levels[index + 1],
            }
        )

    no_events = connection.execute(
        """
        SELECT COUNT(*)
        FROM calls AS c
        WHERE c.campaign = ?
          AND c.started_at >= ?
          AND c.started_at < ?
          AND NOT EXISTS (
              SELECT 1
              FROM call_events AS e
              WHERE e.call_id = c.call_id
          )
        """,
        parameters,
    ).fetchone()[0]

    return {
        "total_calls": total,
        "stage_counts": stage_counts,
        "dropoffs": dropoffs,
        "no_events": no_events,
    }


def timeline_reference(connection, call_id):
    call = connection.execute(
        """
        SELECT duration_seconds
        FROM calls
        WHERE call_id = ?
        """,
        (call_id,),
    ).fetchone()

    if call is None:
        raise ValueError(f"Missing call: {call_id}")

    rows = connection.execute(
        """
        SELECT event_type, occurred_at
        FROM call_events
        WHERE call_id = ?
        ORDER BY occurred_at ASC, event_id ASC
        """,
        (call_id,),
    ).fetchall()

    events = []
    previous_time = None

    for row in rows:
        current_time = datetime.fromisoformat(row["occurred_at"])

        gap = (
            None
            if previous_time is None
            else int((current_time - previous_time).total_seconds())
        )

        events.append(
            {
                "event_type": row["event_type"],
                "occurred_at": row["occurred_at"],
                "gap_seconds": gap,
            }
        )

        previous_time = current_time

    return {
        "duration_seconds": call["duration_seconds"],
        "event_count": len(events),
        "events": events,
    }


def dropoff_reference(connection, campaign):
    rank_case = """
        CASE e.event_type
            WHEN 'call_answered' THEN 1
            WHEN 'greeting_played' THEN 2
            WHEN 'intent_captured' THEN 3
            WHEN 'payment_promise' THEN 4
            WHEN 'transferred' THEN 5
        END
    """

    rows = connection.execute(
        f"""
        SELECT
            c.call_id,
            EXISTS (
                SELECT 1
                FROM call_events AS e
                WHERE e.call_id = c.call_id
            ) AS has_events,
            (
                SELECT e.event_type
                FROM call_events AS e
                WHERE e.call_id = c.call_id
                  AND e.event_type IN (
                      'call_answered',
                      'greeting_played',
                      'intent_captured',
                      'payment_promise',
                      'transferred'
                  )
                ORDER BY {rank_case} DESC
                LIMIT 1
            ) AS highest_stage
        FROM calls AS c
        WHERE c.campaign = ?
        """,
        (campaign,),
    ).fetchall()

    counts = Counter()

    for row in rows:
        category = row["highest_stage"]

        if category is None:
            category = "no_events"

        counts[category] += 1

    return [
        {"last_stage": category, "calls_ended": count}
        for category, count in sorted(
            counts.items(),
            key=lambda item: (-item[1], item[0]),
        )
    ]


def search_reference(connection, stage, minimum, limit):
    rows = connection.execute(
        """
        SELECT
            c.call_id,
            c.campaign,
            c.started_at,
            c.duration_seconds,
            c.agent_note
        FROM calls AS c
        WHERE c.duration_seconds >= ?
          AND EXISTS (
              SELECT 1
              FROM call_events AS e
              WHERE e.call_id = c.call_id
                AND e.event_type = ?
          )
        ORDER BY c.duration_seconds DESC, c.call_id ASC
        LIMIT ?
        """,
        (minimum, stage, limit),
    ).fetchall()

    return [
        {
            "call_id": row["call_id"],
            "campaign": row["campaign"],
            "started_at": row["started_at"],
            "duration_seconds": row["duration_seconds"],
            "agent_note": row["agent_note"],
        }
        for row in rows
    ]


def main():
    if not REPORT_PATH.exists():
        raise SystemExit("Questionnaire raw-results file is missing.")

    if not DB_PATH.exists():
        raise SystemExit("Generated SQLite database is missing.")

    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    questions = {item["question_id"]: item for item in report.get("questions", [])}

    print("========== INDEPENDENT SQLITE VERIFICATION ==========")
    print("Database:", DB_PATH)
    print("Raw results:", REPORT_PATH)
    print("Model:", report.get("model"))

    connection = sqlite3.connect(
        f"file:{DB_PATH.resolve()}?mode=ro",
        uri=True,
    )
    connection.row_factory = sqlite3.Row

    try:
        totals = {
            "calls": connection.execute("SELECT COUNT(*) FROM calls").fetchone()[0],
            "events": connection.execute("SELECT COUNT(*) FROM call_events").fetchone()[
                0
            ],
        }

        print("\nDatabase totals:", totals)
        check("Generated database contains 360 calls", totals["calls"], 360)
        check("Generated database contains 1309 events", totals["events"], 1309)

        print("\n========== QUESTION-BY-QUESTION CHECKS ==========")

        for qid in range(1, 11):
            print(f"\n--- QUESTION {qid} ---")

            question = questions.get(qid)

            if question is None:
                failures.append(f"Q{qid}: missing from raw results")
                print("FAIL: Question missing from raw results.")
                continue

            expected_tool, expected_arguments = EXPECTED[qid]

            try:
                attempt = get_attempt(question)
            except ValueError as exc:
                failures.append(str(exc))
                print("FAIL:", exc)
                continue

            check(
                f"Q{qid}: tool selected",
                attempt.get("tool"),
                expected_tool,
            )
            check(
                f"Q{qid}: arguments match the question",
                attempt.get("arguments"),
                expected_arguments,
            )
            check(
                f"Q{qid}: MCP outcome",
                attempt.get("outcome"),
                "success",
            )

            result = attempt.get("result")

            if not isinstance(result, dict):
                failures.append(f"Q{qid}: structured result missing")
                print("FAIL: Structured MCP result missing.")
                continue

            if qid in (1, 2):
                reference = funnel_reference(
                    connection,
                    expected_arguments["campaign"],
                    expected_arguments["start_date"],
                    expected_arguments["end_date"],
                )

                for key in (
                    "total_calls",
                    "stage_counts",
                    "dropoffs",
                    "no_events",
                ):
                    check(
                        f"Q{qid}: {key}",
                        result.get(key),
                        reference[key],
                    )

            elif qid in (3, 4):
                reference = timeline_reference(
                    connection,
                    expected_arguments["call_id"],
                )

                check(
                    f"Q{qid}: call duration",
                    result.get("duration_seconds"),
                    reference["duration_seconds"],
                )
                check(
                    f"Q{qid}: event count",
                    result.get("event_count"),
                    reference["event_count"],
                )
                check(
                    f"Q{qid}: complete ordered timeline and gaps",
                    [
                        {
                            "event_type": event.get("event_type"),
                            "occurred_at": event.get("occurred_at"),
                            "gap_seconds": event.get("gap_seconds"),
                        }
                        for event in result.get("events", [])
                    ],
                    reference["events"],
                )

            elif qid in (5, 6):
                campaign = expected_arguments["campaign"]
                limit = expected_arguments["limit"]
                reference = dropoff_reference(connection, campaign)[:limit]

                check(
                    f"Q{qid}: complete ordered drop-off categories",
                    result.get("dropoffs"),
                    reference,
                )

            elif qid in (7, 8, 9, 10):
                stage = expected_arguments["stage"]
                minimum = expected_arguments["min_duration_seconds"]
                limit = expected_arguments["limit"]

                reference = search_reference(connection, stage, minimum, limit)

                check(
                    f"Q{qid}: returned result count",
                    result.get("returned_result_rows"),
                    len(reference),
                )

                actual_matches = [
                    {
                        key: row.get(key)
                        for key in (
                            "call_id",
                            "campaign",
                            "started_at",
                            "duration_seconds",
                            "agent_note",
                        )
                    }
                    for row in result.get("matches", [])
                ]

                check(
                    f"Q{qid}: exact ordered call records",
                    actual_matches,
                    reference,
                )

                if qid == 9:
                    nonempty_notes = [
                        {
                            "call_id": row["call_id"],
                            "agent_note": row["agent_note"],
                        }
                        for row in reference
                        if row["agent_note"]
                    ]

                    print(
                        "Q9 calls with nonempty notes:",
                        nonempty_notes,
                    )

        print("\n========== VERIFICATION SUMMARY ==========")
        print("Checks performed:", checks)
        print("Failures:", len(failures))

        if failures:
            print("\nFailed checks:")
            for failure in failures:
                print("-", failure)
            return 1

        print("\nPASS: All structured MCP results match independent SQLite queries.")
        return 0

    finally:
        connection.close()


if __name__ == "__main__":
    sys.exit(main())
