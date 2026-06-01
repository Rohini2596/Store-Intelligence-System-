from fastapi import APIRouter
from sqlalchemy import text

from app.db import SessionLocal

router = APIRouter()

@router.get("/health")
def health():
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}
    except Exception:
        return {"status": "degraded", "database": "unavailable"}