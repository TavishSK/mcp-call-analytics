"""Automated tests for call analytics."""

import sqlite3

import pytest

from call_analytics import analytics


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    """Create an isolated SQLite database for each test."""

    db_path = tmp_path / "test_analytics.db"

    connection = sqlite3.connect(db_path)

    connection.executescript("""
        PRAGMA foreign_keys = ON;

        CREATE TABLE calls (
            call_id TEXT PRIMARY KEY,
            campaign TEXT NOT NULL,
            started_at TEXT NOT NULL,
            duration_seconds INTEGER NOT NULL,
            agent_note TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE call_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            occurred_at TEXT NOT NULL,
            FOREIGN KEY (call_id) REFERENCES calls(call_id)
        );

        CREATE INDEX idx_events_call_timestamp
        ON call_events(call_id, occurred_at);
    """)

    calls = [
        (
            "CALL-0001",
            "campaign_alpha",
            "2026-12-01T10:00:00Z",
            120,
            "Normal fictional note.",
        ),
        (
            "CALL-0002",
            "campaign_alpha",
            "2026-12-01T11:00:00Z",
            300,
            "Another fictional note.",
        ),
        (
            "CALL-0003",
            "campaign_alpha",
            "2026-12-01T12:00:00Z",
            412,
            "Call without events.",
        ),
        (
            "CALL-0004",
            "campaign_beta",
            "2026-12-02T10:00:00Z",
            180,
            "Different campaign.",
        ),
    ]

    connection.executemany(
        """
        INSERT INTO calls (
            call_id,
            campaign,
            started_at,
            duration_seconds,
            agent_note
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        calls,
    )

    # Deliberately insert the first call's events out of order.
    events = [
        (
            "CALL-0001",
            "greeting_played",
            "2026-12-01T10:00:20Z",
        ),
        (
            "CALL-0001",
            "call_answered",
            "2026-12-01T10:00:05Z",
        ),
        (
            "CALL-0001",
            "intent_captured",
            "2026-12-01T10:01:00Z",
        ),
        (
            "CALL-0001",
            "intent_captured",
            "2026-12-01T10:01:00Z",
        ),
        (
            "CALL-0001",
            "hangup",
            "2026-12-01T10:01:10Z",
        ),
        (
            "CALL-0002",
            "call_answered",
            "2026-12-01T11:00:05Z",
        ),
        (
            "CALL-0002",
            "greeting_played",
            "2026-12-01T11:00:15Z",
        ),
        (
            "CALL-0002",
            "hangup",
            "2026-12-01T11:00:30Z",
        ),
        (
            "CALL-0004",
            "call_answered",
            "2026-12-02T10:00:05Z",
        ),
    ]

    connection.executemany(
        """
        INSERT INTO call_events (
            call_id,
            event_type,
            occurred_at
        )
        VALUES (?, ?, ?)
        """,
        events,
    )

    connection.commit()
    connection.close()

    monkeypatch.setattr(analytics, "DB_PATH", db_path)

    return db_path


def test_get_funnel_counts_distinct_calls(test_database):
    """Duplicate events must not inflate funnel counts."""

    result = analytics.get_funnel(
        "campaign_alpha",
        "2026-12-01",
        "2026-12-01",
    )

    assert result["total_calls"] == 3
    assert result["no_events"] == 1

    counts = {item["stage"]: item["calls_reached"] for item in result["stage_counts"]}

    assert counts["call_answered"] == 2
    assert counts["greeting_played"] == 2
    assert counts["intent_captured"] == 1
    assert counts["payment_promise"] == 0
    assert counts["transferred"] == 0


def test_call_timeline_orders_duplicate_events(test_database):
    """Events must be sorted by timestamp and retain duplicates."""

    result = analytics.get_call_timeline("CALL-0001")

    assert result["event_count"] == 5

    timestamps = [event["occurred_at"] for event in result["events"]]

    assert timestamps == sorted(timestamps)

    intent_events = [
        event for event in result["events"] if event["event_type"] == "intent_captured"
    ]

    assert len(intent_events) == 2
    assert intent_events[1]["gap_seconds"] == 0


def test_empty_call_returns_empty_timeline(test_database):
    """Calls without events must return an empty event list."""

    result = analytics.get_call_timeline("CALL-0003")

    assert result["event_count"] == 0
    assert result["events"] == []


def test_top_dropoffs_classifies_all_calls(test_database):
    """Each call must be assigned to exactly one end category."""

    result = analytics.top_dropoffs(
        "campaign_alpha",
        100,
    )

    counts = {item["last_stage"]: item["calls_ended"] for item in result["dropoffs"]}

    assert counts["no_events"] == 1
    assert counts["intent_captured"] == 1
    assert counts["greeting_played"] == 1

    assert sum(counts.values()) == 3


def test_search_calls_does_not_duplicate_matches(test_database):
    """Duplicate events must not duplicate matching calls."""

    result = analytics.search_calls(
        stage="intent_captured",
        min_duration_seconds=100,
        limit=10,
    )

    assert result["returned_result_rows"] == 1
    assert result["matches"][0]["call_id"] == "CALL-0001"


@pytest.mark.parametrize(
    "stage",
    ["INTENT_CAPTURED", "Intent_Captured", " intent_captured "],
)
def test_search_calls_normalizes_stage_input(test_database, stage):
    """Stage matching must be case-insensitive and trim whitespace."""

    result = analytics.search_calls(
        stage=stage,
        min_duration_seconds=100,
        limit=10,
    )

    assert result["stage"] == "intent_captured"
    assert result["returned_result_rows"] == 1
    assert result["matches"][0]["call_id"] == "CALL-0001"


@pytest.mark.parametrize(
    "campaign",
    ["invalid_campaign", ""],
)
def test_invalid_campaign_value_rejected(test_database, campaign):
    with pytest.raises(ValueError):
        analytics.get_funnel(
            campaign,
            "2026-12-01",
            "2026-12-01",
        )


@pytest.mark.parametrize("campaign", [123, None])
def test_invalid_campaign_type_rejected(test_database, campaign):
    with pytest.raises(TypeError):
        analytics.get_funnel(
            campaign,
            "2026-12-01",
            "2026-12-01",
        )


@pytest.mark.parametrize(
    "start_date",
    ["2026-13-01", "01-12-2026", ""],
)
def test_invalid_date_values_rejected(test_database, start_date):
    with pytest.raises(ValueError):
        analytics.get_funnel(
            "campaign_alpha",
            start_date,
            "2026-12-01",
        )


def test_invalid_date_type_rejected(test_database):
    with pytest.raises(TypeError):
        analytics.get_funnel(
            "campaign_alpha",
            None,
            "2026-12-01",
        )


def test_reversed_date_range_rejected(test_database):
    with pytest.raises(ValueError):
        analytics.get_funnel(
            "campaign_alpha",
            "2026-12-02",
            "2026-12-01",
        )


@pytest.mark.parametrize(
    "call_id",
    ["INVALID", "CALL-ABC1", "CALL-123"],
)
def test_invalid_call_id_values_rejected(test_database, call_id):
    with pytest.raises(ValueError):
        analytics.get_call_timeline(call_id)


@pytest.mark.parametrize("call_id", [None, 123])
def test_invalid_call_id_types_rejected(test_database, call_id):
    with pytest.raises(TypeError):
        analytics.get_call_timeline(call_id)


def test_missing_call_rejected(test_database):
    with pytest.raises(ValueError):
        analytics.get_call_timeline("CALL-9999")


def test_invalid_stage_rejected(test_database):
    with pytest.raises(ValueError):
        analytics.search_calls(
            "unknown_stage",
            100,
            10,
        )


def test_invalid_stage_type_rejected(test_database):
    with pytest.raises(TypeError):
        analytics.search_calls(
            None,
            100,
            10,
        )


@pytest.mark.parametrize("duration", [True, "5", None])
def test_invalid_min_duration_types_rejected(test_database, duration):
    with pytest.raises(TypeError):
        analytics.search_calls(
            "intent_captured",
            duration,
            10,
        )


@pytest.mark.parametrize("duration", [-1, 86401])
def test_invalid_min_duration_values_rejected(test_database, duration):
    with pytest.raises(ValueError):
        analytics.search_calls(
            "intent_captured",
            duration,
            10,
        )


@pytest.mark.parametrize("limit", [0, -1, 101])
def test_invalid_search_limit_values_rejected(test_database, limit):
    with pytest.raises(ValueError):
        analytics.search_calls(
            "intent_captured",
            0,
            limit,
        )


@pytest.mark.parametrize("limit", [True, "5", None])
def test_invalid_search_limit_types_rejected(test_database, limit):
    with pytest.raises(TypeError):
        analytics.search_calls(
            "intent_captured",
            0,
            limit,
        )


@pytest.mark.parametrize("limit", [0, -1, 101])
def test_invalid_dropoff_limit_values_rejected(test_database, limit):
    with pytest.raises(ValueError):
        analytics.top_dropoffs(
            "campaign_alpha",
            limit,
        )


@pytest.mark.parametrize("limit", [True, "5"])
def test_invalid_dropoff_limit_types_rejected(test_database, limit):
    with pytest.raises(TypeError):
        analytics.top_dropoffs(
            "campaign_alpha",
            limit,
        )


def test_search_result_limit_respected(test_database):
    result = analytics.search_calls(
        "call_answered",
        0,
        1,
    )

    assert result["returned_result_rows"] <= 1


def test_timeline_hard_row_limit(test_database):
    """A timeline containing more than 100 events must be rejected."""

    connection = sqlite3.connect(test_database)

    connection.executemany(
        """
        INSERT INTO call_events (
            call_id,
            event_type,
            occurred_at
        )
        VALUES (?, ?, ?)
        """,
        [
            (
                "CALL-0001",
                "hangup",
                "2026-12-01T10:02:00Z",
            )
            for _ in range(96)
        ],
    )

    connection.commit()
    connection.close()

    with pytest.raises(RuntimeError, match="row limit"):
        analytics.get_call_timeline("CALL-0001")


def test_database_rejects_writes(test_database):
    """The analytics connection must remain read-only."""

    connection = analytics.open_read_only_database()

    try:
        with pytest.raises(sqlite3.OperationalError):
            connection.execute(
                "DELETE FROM calls WHERE call_id = ?",
                ("CALL-0001",),
            )
    finally:
        connection.close()
