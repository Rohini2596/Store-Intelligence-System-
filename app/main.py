from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.anomalies import router as anomalies_router
from app.db import init_db
from app.funnel import router as funnel_router
from app.health import router as health_router
from app.heatmap import router as heatmap_router
from app.ingestion import router as ingestion_router
from app.metrics import router as metrics_router
from app.recent_events import router as recent_events_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Store Intelligence API",
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(ingestion_router)
app.include_router(metrics_router)
app.include_router(funnel_router)
app.include_router(heatmap_router)
app.include_router(anomalies_router)
app.include_router(recent_events_router)