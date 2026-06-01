from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import EventRecord, VisitorSession, get_db

router = APIRouter()

@router.get("/stores/{store_id}/funnel")
def funnel(store_id: str, db: Session = Depends(get_db)):
    sessions = (
        db.query(VisitorSession)
        .filter(
            VisitorSession.store_id == store_id,
            VisitorSession.is_staff.is_(False),
        )
        .all()
    )

    session_ids = [session.session_id for session in sessions]

    zone_session_ids = set()
    billing_session_ids = set()

    if session_ids:
        events = (
            db.query(EventRecord)
            .filter(
                EventRecord.store_id == store_id,
                EventRecord.session_id.in_(session_ids),
                EventRecord.is_staff.is_(False),
            )
            .all()
        )

        for event in events:
            if event.event_type in {"ZONE_ENTER", "ZONE_DWELL"}:
                zone_session_ids.add(event.session_id)

            if event.event_type == "BILLING_QUEUE_JOIN":
                billing_session_ids.add(event.session_id)

    entry_count = sum(1 for session in sessions if session.entry_time is not None)
    zone_count = len(zone_session_ids)
    billing_count = len(billing_session_ids)
    purchase_count = sum(1 for session in sessions if session.converted)

    return {
        "store_id": store_id,
        "stages": [
            {"stage": "entry", "count": entry_count},
            {"stage": "zone_visit", "count": zone_count},
            {"stage": "billing_queue", "count": billing_count},
            {"stage": "purchase", "count": purchase_count},
        ],
        "dropoff": {
            "entry_to_zone": round(1 - zone_count / entry_count, 4) if entry_count else 0,
            "zone_to_billing": round(1 - billing_count / zone_count, 4) if zone_count else 0,
            "billing_to_purchase": round(1 - purchase_count / billing_count, 4) if billing_count else 0,
        },
    }