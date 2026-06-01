import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

STORE_ID = "ST1008"

def make_event(
    visitor_id,
    event_type,
    timestamp,
    camera_id,
    session_id,
    zone_id=None,
    dwell_ms=0,
    is_staff=False,
    confidence=0.9,
    metadata=None,
):
    base_metadata = {
        "event_source": camera_id,
        "session_id": session_id,
    }

    if metadata:
        base_metadata.update(metadata)

    return {
        "event_id": str(uuid4()),
        "store_id": STORE_ID,
        "camera_id": camera_id,
        "visitor_id": visitor_id,
        "event_type": event_type,
        "timestamp": timestamp.isoformat().replace("+00:00", "Z"),
        "zone_id": zone_id,
        "dwell_ms": dwell_ms,
        "is_staff": is_staff,
        "confidence": confidence,
        "metadata": base_metadata,
    }

def main():
    now = datetime.now(timezone.utc)
    events = []

    for index in range(1, 8):
        visitor_id = f"VIS_{index:03d}"
        session_id = f"SES_{index:03d}"
        start = now - timedelta(minutes=20 - index)

        events.append(make_event(
            visitor_id,
            "ENTRY",
            start,
            "CAM3",
            session_id,
            metadata={"track_id": index, "session_seq": 1},
        ))

        events.append(make_event(
            visitor_id,
            "ZONE_ENTER",
            start + timedelta(seconds=20),
            "CAM2",
            session_id,
            zone_id="MAKEUP",
            metadata={"track_id": index, "session_seq": 2},
        ))

        events.append(make_event(
            visitor_id,
            "ZONE_DWELL",
            start + timedelta(seconds=55),
            "CAM2",
            session_id,
            zone_id="MAKEUP",
            dwell_ms=35000,
            metadata={"track_id": index, "session_seq": 3},
        ))

        if index <= 4:
            events.append(make_event(
                visitor_id,
                "BILLING_QUEUE_JOIN",
                start + timedelta(seconds=95),
                "CAM5",
                session_id,
                zone_id="BILLING_QUEUE",
                metadata={
                    "track_id": index,
                    "queue_depth": index,
                    "session_seq": 4,
                },
            ))

            events.append(make_event(
                visitor_id,
                "PURCHASE_CORRELATED",
                start + timedelta(seconds=170),
                "CAM5",
                session_id,
                zone_id="BILLING_QUEUE",
                metadata={
                    "event_source": "POS",
                    "track_id": index,
                    "queue_wait_ms": 75000,
                    "basket_value_inr": 1200 + index * 100,
                    "invoice_number": f"INV_{index:03d}",
                    "order_id": f"ORD_{index:03d}",
                    "session_seq": 5,
                },
            ))

        events.append(make_event(
            visitor_id,
            "EXIT",
            start + timedelta(seconds=220),
            "CAM3",
            session_id,
            metadata={"track_id": index, "session_seq": 6},
        ))

    events.append(make_event(
        "STAFF_001",
        "ZONE_DWELL",
        now - timedelta(minutes=5),
        "CAM4",
        "STAFF_SHIFT_001",
        zone_id="ZONE_BACKROOM",
        dwell_ms=120000,
        is_staff=True,
        metadata={"track_id": 99, "session_seq": 1},
    ))

    output = Path("outputs/events.jsonl")
    output.parent.mkdir(exist_ok=True)

    with output.open("w", encoding="utf-8") as file:
        for item in events:
            file.write(json.dumps(item) + "\n")

    print(f"Wrote {len(events)} events to {output}")

if __name__ == "__main__":
    main()