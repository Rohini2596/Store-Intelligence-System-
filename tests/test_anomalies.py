from datetime import datetime, timedelta, timezone
from uuid import uuid4

def event(event_type, visitor_id, timestamp=None, zone_id=None, metadata=None, dwell_ms=0):
    return {
        "event_id": str(uuid4()),
        "store_id": "ST1008",
        "camera_id": "CAM5",
        "visitor_id": visitor_id,
        "event_type": event_type,
        "timestamp": (timestamp or datetime.now(timezone.utc)).isoformat(),
        "zone_id": zone_id,
        "dwell_ms": dwell_ms,
        "is_staff": False,
        "confidence": 0.9,
        "metadata": metadata or {"session_id": visitor_id, "event_source": "CAM5"},
    }

def test_heatmap_returns_weighted_score(client):
    payload = {
        "events": [
            event("ZONE_ENTER", "VIS_001", zone_id="MAKEUP"),
            event("ZONE_DWELL", "VIS_001", zone_id="MAKEUP", dwell_ms=60000),
            event("ZONE_ENTER", "VIS_002", zone_id="MAKEUP"),
            event("ZONE_DWELL", "VIS_002", zone_id="MAKEUP", dwell_ms=60000),
            event("ZONE_ENTER", "VIS_003", zone_id="SKINCARE"),
            event("ZONE_DWELL", "VIS_003", zone_id="SKINCARE", dwell_ms=30000),
        ]
    }

    client.post("/events/ingest", json=payload)
    response = client.get("/stores/ST1008/heatmap")

    zones = {item["zone"]: item for item in response.json()["zones"]}

    assert "MAKEUP" in zones
    assert zones["MAKEUP"]["heat_score"] >= zones["SKINCARE"]["heat_score"]

def test_stale_feed_anomaly(client):
    old_time = datetime.now(timezone.utc) - timedelta(minutes=20)

    client.post("/events/ingest", json={
        "events": [event("ENTRY", "VIS_001", timestamp=old_time)]
    })

    response = client.get("/stores/ST1008/anomalies")
    anomaly_types = [item["type"] for item in response.json()["anomalies"]]

    assert "STALE_FEED" in anomaly_types

def test_queue_spike_anomaly(client):
    client.post("/events/ingest", json={
        "events": [
            event(
                "BILLING_QUEUE_JOIN",
                "VIS_001",
                metadata={
                    "session_id": "SES_001",
                    "event_source": "CAM5",
                    "queue_depth": 6,
                },
            )
        ]
    })

    response = client.get("/stores/ST1008/anomalies")
    anomaly_types = [item["type"] for item in response.json()["anomalies"]]

    assert "BILLING_QUEUE_SPIKE" in anomaly_types