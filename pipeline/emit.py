from datetime import datetime, timezone
from uuid import uuid4

STORE_ID = "ST1008"

def make_event(
    *,
    camera_id: str,
    visitor_id: str,
    event_type: str,
    timestamp: datetime | None = None,
    zone_id: str | None = None,
    dwell_ms: int = 0,
    is_staff: bool = False,
    confidence: float = 0.9,
    metadata: dict | None = None,
):
    timestamp = timestamp or datetime.now(timezone.utc)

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
        "metadata": metadata or {},
    }