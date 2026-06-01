from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import EventRecord, VisitorSession, get_db

router = APIRouter()

BASELINE_CONVERSION_RATE = 0.35

@router.get("/stores/{store_id}/anomalies")
def anomalies(store_id: str, db: Session = Depends(get_db)):
    results = []

    sessions = (
        db.query(VisitorSession)
        .filter(
            VisitorSession.store_id == store_id,
            VisitorSession.is_staff.is_(False),
        )
        .all()
    )

    visitors = [session for session in sessions if session.entry_time is not None]
    purchases = [session for session in sessions if session.converted]

    conversion_rate = len(purchases) / len(visitors) if visitors else 0

    if visitors and conversion_rate < BASELINE_CONVERSION_RATE * 0.5:
        results.append({
            "type": "CONVERSION_DROP",
            "severity": "WARN",
            "message": f"Conversion rate {conversion_rate:.2%} is materially below baseline.",
        })

    if not visitors:
        results.append({
            "type": "EMPTY_STORE",
            "severity": "WARN",
            "message": "No customer sessions detected for this store.",
        })

    latest = (
        db.query(EventRecord)
        .filter(EventRecord.store_id == store_id)
        .order_by(EventRecord.timestamp.desc())
        .first()
    )

    if latest:
        latest_timestamp = latest.timestamp
        if latest_timestamp.tzinfo is None:
            latest_timestamp = latest_timestamp.replace(tzinfo=timezone.utc)
        age_seconds = (datetime.now(timezone.utc) - latest_timestamp).total_seconds()
        if age_seconds > 600:
            results.append({
                "type": "STALE_FEED",
                "severity": "WARN" if age_seconds < 1800 else "CRITICAL",
                "message": "No events received in the last 10 minutes.",
            })
    latest_queue = (
        db.query(EventRecord)
        .filter(
            EventRecord.store_id == store_id,
            EventRecord.event_type == "BILLING_QUEUE_JOIN",
            EventRecord.is_staff.is_(False),
        )
        .order_by(EventRecord.timestamp.desc())
        .first()
    )

    queue_depth = 0
    if latest_queue and latest_queue.metadata_json:
        queue_depth = latest_queue.metadata_json.get("queue_depth", 0) or 0

    if queue_depth >= 5:
        results.append({
            "type": "BILLING_QUEUE_SPIKE",
            "severity": "CRITICAL" if queue_depth >= 8 else "WARN",
            "message": f"Queue depth is {queue_depth}.",
        })

    return {
        "store_id": store_id,
        "anomalies": results,
    }