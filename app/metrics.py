from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import EventRecord, VisitorSession, ZoneMetric, get_db

router = APIRouter()

def safe_confidence(confidence_sum: float, confidence_count: int) -> float:
    if confidence_count <= 0:
        return 0
    return round(confidence_sum / confidence_count, 4)

@router.get("/stores/{store_id}/metrics")
def store_metrics(store_id: str, db: Session = Depends(get_db)):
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

    total_revenue = sum(session.purchase_amount or 0 for session in purchases)
    queue_waits = [session.queue_wait_ms for session in purchases if session.queue_wait_ms]

    confidence_sum = sum(session.confidence_sum for session in sessions)
    confidence_count = sum(session.confidence_count for session in sessions)

    dwell_rows = (
        db.query(ZoneMetric)
        .filter(ZoneMetric.store_id == store_id)
        .all()
    )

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

    current_queue_depth = 0
    if latest_queue and latest_queue.metadata_json:
        current_queue_depth = latest_queue.metadata_json.get("queue_depth", 0) or 0

    return {
        "store_id": store_id,
        "unique_visitors": len(visitors),
        "purchases": len(purchases),
        "conversion_rate": round(len(purchases) / len(visitors), 4) if visitors else 0,
        "revenue_inr": round(total_revenue, 2),
        "avg_basket_value_inr": round(total_revenue / len(purchases), 2) if purchases else 0,
        "current_queue_depth": current_queue_depth,
        "avg_queue_wait_ms": round(sum(queue_waits) / len(queue_waits), 2) if queue_waits else 0,
        "avg_dwell_ms_by_zone": {
            row.zone_id: round(row.total_dwell_ms / row.visit_count, 2)
            if row.visit_count
            else row.total_dwell_ms
            for row in dwell_rows
        },
        "data_confidence": safe_confidence(confidence_sum, confidence_count),
    }