from datetime import datetime, timezone
from uuid import uuid4

def event(event_type, visitor_id, camera_id="CAM3", zone_id=None, is_staff=False, metadata=None, dwell_ms=0):
    session_id = metadata.get("session_id") if metadata else visitor_id

    return {
        "event_id": str(uuid4()),
        "store_id": "ST1008",
        "camera_id": camera_id,
        "visitor_id": visitor_id,
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "zone_id": zone_id,
        "dwell_ms": dwell_ms,
        "is_staff": is_staff,
        "confidence": 0.9,
        "metadata": metadata or {"session_id": session_id, "event_source": camera_id},
    }

def test_metrics_empty_store(client):
    response = client.get("/stores/ST1008/metrics")

    assert response.status_code == 200
    assert response.json()["unique_visitors"] == 0
    assert response.json()["conversion_rate"] == 0

def test_metrics_excludes_staff(client):
    payload = {
        "events": [
            event("ENTRY", "VIS_001", metadata={"session_id": "SES_001", "event_source": "CAM3"}),
            event(
                "ZONE_DWELL",
                "STAFF_001",
                camera_id="CAM4",
                zone_id="ZONE_BACKROOM",
                is_staff=True,
                dwell_ms=60000,
                metadata={"session_id": "STAFF_SHIFT_001", "event_source": "CAM4"},
            ),
        ]
    }

    client.post("/events/ingest", json=payload)
    response = client.get("/stores/ST1008/metrics")

    assert response.status_code == 200
    assert response.json()["unique_visitors"] == 1
    assert "ZONE_BACKROOM" not in response.json()["avg_dwell_ms_by_zone"]

def test_metrics_conversion_and_queue_wait(client):
    payload = {
        "events": [
            event("ENTRY", "VIS_001", metadata={"session_id": "SES_001", "event_source": "CAM3"}),
            event(
                "BILLING_QUEUE_JOIN",
                "VIS_001",
                camera_id="CAM5",
                zone_id="BILLING_QUEUE",
                metadata={
                    "session_id": "SES_001",
                    "event_source": "CAM5",
                    "queue_depth": 3,
                },
            ),
            event(
                "PURCHASE_CORRELATED",
                "VIS_001",
                camera_id="CAM5",
                zone_id="BILLING_QUEUE",
                metadata={
                    "session_id": "SES_001",
                    "event_source": "POS",
                    "queue_wait_ms": 90000,
                    "basket_value_inr": 1200,
                },
            ),
        ]
    }

    client.post("/events/ingest", json=payload)
    response = client.get("/stores/ST1008/metrics")
    body = response.json()

    assert body["unique_visitors"] == 1
    assert body["purchases"] == 1
    assert body["conversion_rate"] == 1
    assert body["current_queue_depth"] == 3
    assert body["avg_queue_wait_ms"] == 90000
    assert body["revenue_inr"] == 1200