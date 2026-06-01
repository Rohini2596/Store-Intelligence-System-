from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import ZoneMetric, get_db

router = APIRouter()

def safe_confidence(confidence_sum: float, confidence_count: int) -> float:
    if confidence_count <= 0:
        return 0
    return round(confidence_sum / confidence_count, 4)

@router.get("/stores/{store_id}/heatmap")
def heatmap(store_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(ZoneMetric)
        .filter(ZoneMetric.store_id == store_id)
        .all()
    )

    max_visits = max([row.visit_count for row in rows], default=1)
    max_dwell = max([row.total_dwell_ms for row in rows], default=1)

    zones = []

    for row in rows:
        visit_score = row.visit_count / max_visits if max_visits else 0
        dwell_score = row.total_dwell_ms / max_dwell if max_dwell else 0
        heat_score = round((0.5 * visit_score + 0.5 * dwell_score) * 100, 2)

        zones.append({
            "zone": row.zone_id,
            "visits": row.visit_count,
            "total_dwell_ms": row.total_dwell_ms,
            "heat_score": heat_score,
            "data_confidence": safe_confidence(row.confidence_sum, row.confidence_count),
        })

    zones.sort(key=lambda item: item["heat_score"], reverse=True)

    return {
        "store_id": store_id,
        "zones": zones,
    }