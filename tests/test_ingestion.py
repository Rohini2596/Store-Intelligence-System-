from datetime import datetime, timezone
from uuid import uuid4

def make_event(event_id=None, event_type="ENTRY", visitor_id="VIS_001", session_id="SES_001", is_staff=False):
    return {
        "event_id": str(event_id or uuid4()),
        "store_id": "ST1008",
        "camera_id": "CAM3",
        "visitor_id": visitor_id,
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "zone_id": None,
        "dwell_ms": 0,
        "is_staff": is_staff,
        "confidence": 0.91,
        "metadata": {
            "event_source": "CAM3",
            "track_id": 1,
            "session_id": session_id,
        },
    }

def test_ingest_accepts_event(client):
    response = client.post("/events/ingest", json={"events": [make_event()]})

    assert response.status_code == 200
    assert response.json()["accepted"] == 1

def test_ingest_is_idempotent(client):
    event_id = uuid4()
    payload = {"events": [make_event(event_id=event_id)]}

    first = client.post("/events/ingest", json=payload)
    second = client.post("/events/ingest", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["accepted"] == 1
    assert second.json()["duplicates"] == 1

def test_batch_can_update_same_session_multiple_times(client):
    payload = {
        "events": [
            make_event(event_type="ENTRY", visitor_id="VIS_001", session_id="SES_001"),
            make_event(event_type="ZONE_ENTER", visitor_id="VIS_001", session_id="SES_001"),
            make_event(event_type="EXIT", visitor_id="VIS_001", session_id="SES_001"),
        ]
    }

    response = client.post("/events/ingest", json=payload)

    assert response.status_code == 200
    assert response.json()["accepted"] == 3