"""Read-only call analytics operations."""

from __future__ import annotations

import sqlite3
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = ROOT_DIR / "data" / "call_analytics.db"

ALLOWED_CAMPAIGNS = frozenset(
    {
        "campaign_alpha",
        "campaign_beta",
    }
)

FUNNEL_STAGES = (
    "call_answered",
    "greeting_played",
    "intent_captured",
    "payment_promise",
    "transferred",
)

MAX_ROWS = 100


FUNNEL_SQL = """
WITH filtered_calls AS (
    SELECT call_id
    FROM calls
    WHERE campaign = ?
      AND started_at >= ?
      AND started_at < ?
),
call_stage_presence AS (
    SELECT
        fc.call_id,

        MAX(CASE WHEN e.event_type = 'call_answered'
            THEN 1 ELSE 0 END) AS call_answered,

        MAX(CASE WHEN e.event_type = 'greeting_played'
            THEN 1 ELSE 0 END) AS greeting_played,

        MAX(CASE WHEN e.event_type = 'intent_captured'
            THEN 1 ELSE 0 END) AS intent_captured,

        MAX(CASE WHEN e.event_type = 'payment_promise'
            THEN 1 ELSE 0 END) AS payment_promise,

        MAX(CASE WHEN e.event_type = 'transferred'
            THEN 1 ELSE 0 END) AS transferred,

        CASE WHEN COUNT(e.event_id) = 0
            THEN 1 ELSE 0 END AS no_events

    FROM filtered_calls AS fc
    LEFT JOIN call_events AS e
        ON e.call_id = fc.call_id
    GROUP BY fc.call_id
)
SELECT
    COUNT(*) AS total_calls,

    COALESCE(SUM(call_answered), 0) AS call_answered,
    COALESCE(SUM(greeting_played), 0) AS greeting_played,
    COALESCE(SUM(intent_captured), 0) AS intent_captured,
    COALESCE(SUM(payment_promise), 0) AS payment_promise,
    COALESCE(SUM(transferred), 0) AS transferred,

    COALESCE(SUM(no_events), 0) AS no_events,

    COALESCE(SUM(
        CASE WHEN call_answered = 0
        THEN 1 ELSE 0 END
    ), 0) AS drop_before_call_answered,

    COALESCE(SUM(
        CASE WHEN call_answered = 1 AND greeting_played = 0
        THEN 1 ELSE 0 END
    ), 0) AS drop_after_call_answered,

    COALESCE(SUM(
        CASE WHEN greeting_played = 1 AND intent_captured = 0
        THEN 1 ELSE 0 END
    ), 0) AS drop_after_greeting_played,

    COALESCE(SUM(
        CASE WHEN intent_captured = 1 AND payment_promise = 0
        THEN 1 ELSE 0 END
    ), 0) AS drop_after_intent_captured,

    COALESCE(SUM(
        CASE WHEN payment_promise = 1 AND transferred = 0
        THEN 1 ELSE 0 END
    ), 0) AS drop_after_payment_promise

FROM call_stage_presence;
"""


def validate_campaign(campaign: str) -> None:
    """Validate a campaign identifier."""
    if not isinstance(campaign, str):
        raise TypeError("campaign must be a string.")

    if len(campaign) > 32:
        raise ValueError("campaign must not exceed 32 characters.")

    if campaign not in ALLOWED_CAMPAIGNS:
        raise ValueError(
            "Invalid campaign. Allowed values: campaign_alpha, campaign_beta."
        )


def validate_date(value: str, field_name: str) -> date:
    """Validate a date in YYYY-MM-DD format."""
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string.")

    if len(value) != 10:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")

    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid YYYY-MM-DD date.") from exc

    if parsed.isoformat() != value:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")

    return parsed


def utc_midnight(value: date) -> str:
    """Convert a date into its UTC midnight timestamp."""
    return datetime.combine(
        value,
        time.min,
        tzinfo=UTC,
    ).strftime("%Y-%m-%dT%H:%M:%SZ")


def open_read_only_database() -> sqlite3.Connection:
    """Open the project SQLite database in read-only mode."""
    if not DB_PATH.is_file():
        raise FileNotFoundError(
            "Analytics database not found. Run scripts/generate_data.py first."
        )

    database_uri = f"{DB_PATH.as_uri()}?mode=ro"

    connection = sqlite3.connect(
        database_uri,
        uri=True,
        timeout=5.0,
    )

    connection.row_factory = sqlite3.Row

    # Additional protection against accidental modifications.
    connection.execute("PRAGMA query_only = ON")

    return connection


def get_funnel(
    campaign: str,
    start_date: str,
    end_date: str,
) -> dict[str, object]:
    """
    Return distinct call counts at each funnel stage.

    Date filtering uses calls.started_at in UTC.
    The end date is inclusive.
    """
    validate_campaign(campaign)

    start_day = validate_date(start_date, "start_date")
    end_day = validate_date(end_date, "end_date")

    if end_day < start_day:
        raise ValueError("end_date must be on or after start_date.")

    try:
        end_exclusive_day = end_day + timedelta(days=1)
    except OverflowError as exc:
        raise ValueError("end_date is too late.") from exc

    start_bound = utc_midnight(start_day)
    end_bound = utc_midnight(end_exclusive_day)

    connection = open_read_only_database()

    try:
        row = connection.execute(
            FUNNEL_SQL,
            (campaign, start_bound, end_bound),
        ).fetchone()
    except sqlite3.Error as exc:
        raise RuntimeError("Unable to retrieve funnel analytics.") from exc
    finally:
        connection.close()

    if row is None:
        raise RuntimeError("Funnel query returned no result.")

    total_calls = int(row["total_calls"])

    stage_counts = [
        {
            "stage": stage,
            "calls_reached": int(row[stage]),
        }
        for stage in FUNNEL_STAGES
    ]

    dropoff_columns = (
        ("all_calls", "call_answered", "drop_before_call_answered"),
        ("call_answered", "greeting_played", "drop_after_call_answered"),
        ("greeting_played", "intent_captured", "drop_after_greeting_played"),
        ("intent_captured", "payment_promise", "drop_after_intent_captured"),
        ("payment_promise", "transferred", "drop_after_payment_promise"),
    )

    dropoffs = [
        {
            "from_stage": from_stage,
            "to_stage": to_stage,
            "calls_dropped": int(row[column]),
        }
        for from_stage, to_stage, column in dropoff_columns
    ]

    result_rows = len(stage_counts) + len(dropoffs)

    if result_rows > MAX_ROWS:
        raise RuntimeError("Funnel result exceeded the maximum row limit.")

    return {
        "campaign": campaign,
        "date_range": {
            "start_date": start_date,
            "end_date": end_date,
            "timezone": "UTC",
            "end_date_inclusive": True,
        },
        "total_calls": total_calls,
        "stage_counts": stage_counts,
        "dropoffs": dropoffs,
        "no_events": int(row["no_events"]),
        "maximum_result_rows": MAX_ROWS,
        "returned_result_rows": result_rows,
    }


def validate_call_id(call_id: str) -> None:
    """Validate the fictional call identifier."""
    if not isinstance(call_id, str):
        raise TypeError("call_id must be a string.")

    if (
        len(call_id) != 9
        or not call_id.startswith("CALL-")
        or not call_id[5:].isdigit()
    ):
        raise ValueError("call_id must follow the format CALL-0001.")


def get_call_timeline(call_id: str) -> dict[str, object]:
    """Return chronologically ordered events and gaps for one call."""
    validate_call_id(call_id)

    connection = open_read_only_database()

    try:
        call = connection.execute(
            """
            SELECT
                call_id,
                campaign,
                started_at,
                duration_seconds
            FROM calls
            WHERE call_id = ?
            """,
            (call_id,),
        ).fetchone()

        if call is None:
            raise ValueError("Call ID was not found.")

        events = connection.execute(
            """
            SELECT
                event_id,
                event_type,
                occurred_at
            FROM call_events
            WHERE call_id = ?
            ORDER BY occurred_at ASC, event_id ASC
            LIMIT ?
            """,
            (call_id, MAX_ROWS + 1),
        ).fetchall()

    except sqlite3.Error as exc:
        raise RuntimeError("Unable to retrieve call timeline.") from exc

    finally:
        connection.close()

    if len(events) > MAX_ROWS:
        raise RuntimeError("Call timeline exceeded the maximum row limit.")

    timeline = []
    previous_timestamp = None

    for event in events:
        current_timestamp = datetime.fromisoformat(event["occurred_at"])

        gap_seconds = None

        if previous_timestamp is not None:
            gap_seconds = int((current_timestamp - previous_timestamp).total_seconds())

        timeline.append(
            {
                "event_id": event["event_id"],
                "event_type": event["event_type"],
                "occurred_at": event["occurred_at"],
                "gap_seconds": gap_seconds,
            }
        )

        previous_timestamp = current_timestamp

    return {
        "call_id": call["call_id"],
        "campaign": call["campaign"],
        "started_at": call["started_at"],
        "duration_seconds": call["duration_seconds"],
        "event_count": len(timeline),
        "events": timeline,
        "maximum_result_rows": MAX_ROWS,
    }


def validate_limit(limit: int) -> None:
    """Validate a requested result limit."""
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise TypeError("limit must be an integer.")

    if limit < 1 or limit > MAX_ROWS:
        raise ValueError(f"limit must be between 1 and {MAX_ROWS}.")


def top_dropoffs(
    campaign: str,
    limit: int,
) -> dict[str, object]:
    """Rank the stages where calls most frequently end."""
    validate_campaign(campaign)
    validate_limit(limit)

    query = """
    WITH per_call AS (
        SELECT
            c.call_id,
            COUNT(e.event_id) AS event_count,

            MAX(
                CASE e.event_type
                    WHEN 'call_answered' THEN 1
                    WHEN 'greeting_played' THEN 2
                    WHEN 'intent_captured' THEN 3
                    WHEN 'payment_promise' THEN 4
                    WHEN 'transferred' THEN 5
                    ELSE NULL
                END
            ) AS highest_stage

        FROM calls AS c

        LEFT JOIN call_events AS e
            ON e.call_id = c.call_id

        WHERE c.campaign = ?

        GROUP BY c.call_id
    ),

    classified AS (
        SELECT
            CASE
                WHEN event_count = 0 THEN 'no_events'
                WHEN highest_stage IS NULL
                    THEN 'before_call_answered'
                WHEN highest_stage = 1 THEN 'call_answered'
                WHEN highest_stage = 2 THEN 'greeting_played'
                WHEN highest_stage = 3 THEN 'intent_captured'
                WHEN highest_stage = 4 THEN 'payment_promise'
                WHEN highest_stage = 5 THEN 'transferred'
            END AS last_stage

        FROM per_call
    )

    SELECT
        last_stage,
        COUNT(*) AS calls_ended

    FROM classified

    GROUP BY last_stage

    ORDER BY
        calls_ended DESC,
        CASE last_stage
            WHEN 'no_events' THEN 0
            WHEN 'before_call_answered' THEN 1
            WHEN 'call_answered' THEN 2
            WHEN 'greeting_played' THEN 3
            WHEN 'intent_captured' THEN 4
            WHEN 'payment_promise' THEN 5
            WHEN 'transferred' THEN 6
        END ASC

    LIMIT ?
    """

    connection = open_read_only_database()

    try:
        rows = connection.execute(
            query,
            (campaign, limit),
        ).fetchall()

    except sqlite3.Error as exc:
        raise RuntimeError("Unable to retrieve drop-off analytics.") from exc

    finally:
        connection.close()

    if len(rows) > MAX_ROWS:
        raise RuntimeError("Drop-off results exceeded the maximum row limit.")

    dropoffs = [
        {
            "last_stage": row["last_stage"],
            "calls_ended": int(row["calls_ended"]),
        }
        for row in rows
    ]

    return {
        "campaign": campaign,
        "dropoffs": dropoffs,
        "requested_limit": limit,
        "maximum_result_rows": MAX_ROWS,
        "returned_result_rows": len(dropoffs),
    }


def validate_stage(stage: str) -> str:
    """Validate and normalize a requested funnel stage."""
    if not isinstance(stage, str):
        raise TypeError("stage must be a string.")

    if len(stage) > 32:
        raise ValueError("stage must not exceed 32 characters.")

    normalized_stage = stage.strip().lower()

    if normalized_stage not in FUNNEL_STAGES:
        raise ValueError("Invalid stage. Allowed values: " + ", ".join(FUNNEL_STAGES))

    return normalized_stage


def validate_min_duration(min_duration_seconds: int) -> None:
    """Validate the minimum call duration."""
    if isinstance(min_duration_seconds, bool) or not isinstance(
        min_duration_seconds, int
    ):
        raise TypeError("min_duration_seconds must be an integer.")

    if not 0 <= min_duration_seconds <= 86400:
        raise ValueError("min_duration_seconds must be between 0 and 86400.")


def search_calls(
    stage: str,
    min_duration_seconds: int,
    limit: int,
) -> dict[str, object]:
    """Find calls reaching a stage and meeting a duration threshold."""
    stage = validate_stage(stage)
    validate_min_duration(min_duration_seconds)
    validate_limit(limit)

    query = """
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
    ORDER BY
        c.duration_seconds DESC,
        c.call_id ASC
    LIMIT ?
    """

    connection = open_read_only_database()

    try:
        rows = connection.execute(
            query,
            (min_duration_seconds, stage, limit),
        ).fetchall()

    except sqlite3.Error as exc:
        raise RuntimeError("Unable to search call records.") from exc

    finally:
        connection.close()

    if len(rows) > MAX_ROWS:
        raise RuntimeError("Search results exceeded the maximum row limit.")

    matches = [
        {
            "call_id": row["call_id"],
            "campaign": row["campaign"],
            "started_at": row["started_at"],
            "duration_seconds": row["duration_seconds"],
            "agent_note": row["agent_note"],
        }
        for row in rows
    ]

    return {
        "stage": stage,
        "min_duration_seconds": min_duration_seconds,
        "matches": matches,
        "requested_limit": limit,
        "maximum_result_rows": MAX_ROWS,
        "returned_result_rows": len(matches),
    }
