from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import EventRecord, VisitorSession, ZoneMetric, get_db
from app.models import IngestRequest, StoreEvent

router = APIRouter()

MAX_BATCH_SIZE = 500

def get_session_id(event: StoreEvent) -> str:
    return event.metadata.session_id or event.visitor_id

def update_visitor_session(
    db: Session,
    event: StoreEvent,
    session_cache: dict[str, VisitorSession],
) -> None:
    session_id = get_session_id(event)

    session = session_cache.get(session_id)

    if session is None:
        session = db.get(VisitorSession, session_id)

    if session is None:
        session = VisitorSession(
            session_id=session_id,
            visitor_id=event.visitor_id,
            store_id=event.store_id,
            is_staff=event.is_staff,
            confidence_sum=0,
            confidence_count=0,
        )
        db.add(session)

    session_cache[session_id] = session

    session.is_staff = session.is_staff or event.is_staff
    session.confidence_sum += event.confidence
    session.confidence_count += 1

    if event.event_type in {"ENTRY", "REENTRY"}:
        if session.entry_time is None or event.timestamp < session.entry_time:
            session.entry_time = event.timestamp

    if event.event_type == "EXIT":
        if session.exit_time is None or event.timestamp > session.exit_time:
            session.exit_time = event.timestamp

    if event.event_type == "PURCHASE_CORRELATED":
        session.converted = True
        session.purchase_amount = event.metadata.basket_value_inr or session.purchase_amount
        session.queue_wait_ms = event.metadata.queue_wait_ms or session.queue_wait_ms

def update_zone_metrics(
    db: Session,
    event: StoreEvent,
    zone_cache: dict[tuple[str, str], ZoneMetric],
) -> None:
    if event.is_staff:
        return

    if not event.zone_id:
        return

    if event.event_type not in {"ZONE_ENTER", "ZONE_DWELL"}:
        return

    key = (event.store_id, event.zone_id)
    metric = zone_cache.get(key)

    if metric is None:
        metric = (
            db.query(ZoneMetric)
            .filter(
                ZoneMetric.store_id == event.store_id,
                ZoneMetric.zone_id == event.zone_id,
            )
            .first()
        )

    if metric is None:
        metric = ZoneMetric(
            store_id=event.store_id,
            zone_id=event.zone_id,
            visit_count=0,
            total_dwell_ms=0,
            confidence_sum=0,
            confidence_count=0,
        )
        db.add(metric)

    zone_cache[key] = metric

    if event.event_type == "ZONE_ENTER":
        metric.visit_count += 1

    if event.event_type == "ZONE_DWELL":
        metric.total_dwell_ms += event.dwell_ms

    metric.confidence_sum += event.confidence
    metric.confidence_count += 1

@router.post("/events/ingest")
def ingest_events(payload: IngestRequest, db: Session = Depends(get_db)):
    if len(payload.events) > MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "batch_too_large",
                "message": f"Batch size cannot exceed {MAX_BATCH_SIZE} events.",
            },
        )

    accepted = 0
    duplicates = 0
    errors = []

    session_cache: dict[str, VisitorSession] = {}
    zone_cache: dict[tuple[str, str], ZoneMetric] = {}

    try:
        for event in payload.events:
            existing = db.get(EventRecord, str(event.event_id))

            if existing:
                duplicates += 1
                continue

            session_id = get_session_id(event)

            record = EventRecord(
                event_id=str(event.event_id),
                store_id=event.store_id,
                camera_id=event.camera_id,
                visitor_id=event.visitor_id,
                session_id=session_id,
                event_type=event.event_type,
                timestamp=event.timestamp,
                zone_id=event.zone_id,
                dwell_ms=event.dwell_ms,
                is_staff=event.is_staff,
                confidence=event.confidence,
                metadata_json=event.metadata.model_dump(),
            )

            db.add(record)
            update_visitor_session(db, event, session_cache)
            update_zone_metrics(db, event, zone_cache)

            accepted += 1

        db.commit()

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail={
                "error": "database_unavailable",
                "message": str(exc),
            },
        )

    return {
        "accepted": accepted,
        "duplicates": duplicates,
        "errors": errors,
    }