from datetime import datetime, timezone
from uuid import uuid4

def event(event_type, visitor_id, session_id):
    return {
        "event_id": str(uuid4()),
        "store_id": "ST1008",
        "camera_id": "CAM3",
        "visitor_id": visitor_id,
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "zone_id": "MAKEUP" if event_type.startswith("ZONE") else None,
        "dwell_ms": 0,
        "is_staff": False,
        "confidence": 0.9,
        "metadata": {
            "session_id": session_id,
            "event_source": "CAM3",
        },
    }

def test_funnel_is_session_based(client):
    payload = {
        "events": [
            event("ENTRY", "VIS_001", "SES_001"),
            event("REENTRY", "VIS_001", "SES_001"),
            event("ZONE_ENTER", "VIS_001", "SES_001"),
            event("BILLING_QUEUE_JOIN", "VIS_001", "SES_001"),
            event("PURCHASE_CORRELATED", "VIS_001", "SES_001"),
        ]
    }

    client.post("/events/ingest", json=payload)
    response = client.get("/stores/ST1008/funnel")
    stages = {item["stage"]: item["count"] for item in response.json()["stages"]}

    assert stages["entry"] == 1
    assert stages["zone_visit"] == 1
    assert stages["billing_queue"] == 1
    assert stages["purchase"] == 1