from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import EventRecord, get_db

router = APIRouter()

@router.get("/stores/{store_id}/events/recent")
def recent_events(store_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(EventRecord)
        .filter(EventRecord.store_id == store_id)
        .order_by(EventRecord.timestamp.desc())
        .limit(20)
        .all()
    )

    return {
        "store_id": store_id,
        "events": [
            {
                "event_id": row.event_id,
                "timestamp": row.timestamp.isoformat(),
                "camera_id": row.camera_id,
                "visitor_id": row.visitor_id,
                "session_id": row.session_id,
                "event_type": row.event_type,
                "zone_id": row.zone_id,
                "dwell_ms": row.dwell_ms,
                "is_staff": row.is_staff,
                "confidence": row.confidence,
                "metadata": row.metadata_json,
            }
            for row in rows
        ],
    }