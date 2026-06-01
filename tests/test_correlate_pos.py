from datetime import datetime, timezone

from pipeline.correlate_pos import (
    parse_ts,
    find_nearest_billing_session,
)


def test_parse_ts():
    ts = parse_ts("2026-04-10T10:00:00Z")

    assert ts.year == 2026


def test_find_nearest_billing_session():
    txn_ts = datetime(
        2026, 4, 10, 10, 5, 0,
        tzinfo=timezone.utc
    )

    events = [
        {
            "event_type": "BILLING_QUEUE_JOIN",
            "timestamp": "2026-04-10T10:00:00Z",
            "is_staff": False,
        },
        {
            "event_type": "BILLING_QUEUE_JOIN",
            "timestamp": "2026-04-10T09:00:00Z",
            "is_staff": False,
        },
    ]

    match = find_nearest_billing_session(
        events,
        txn_ts,
        window_minutes=10,
    )

    assert match is not None
    assert match["timestamp"] == "2026-04-10T10:00:00Z"


def test_staff_events_are_ignored():
    txn_ts = datetime(
        2026, 4, 10, 10, 5, 0,
        tzinfo=timezone.utc
    )

    events = [
        {
            "event_type": "BILLING_QUEUE_JOIN",
            "timestamp": "2026-04-10T10:00:00Z",
            "is_staff": True,
        }
    ]

    match = find_nearest_billing_session(
        events,
        txn_ts,
        window_minutes=10,
    )

    assert match is None