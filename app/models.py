from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

EventType = Literal[
    "ENTRY",
    "EXIT",
    "REENTRY",
    "ZONE_ENTER",
    "ZONE_EXIT",
    "ZONE_DWELL",
    "BILLING_QUEUE_JOIN",
    "BILLING_QUEUE_EXIT",
    "PURCHASE_CORRELATED",
]

class EventMetadata(BaseModel):
    event_source: str | None = None
    track_id: int | None = None
    session_id: str | None = None
    session_seq: int | None = None
    queue_depth: int | None = None
    queue_wait_ms: int | None = None
    basket_value_inr: float | None = None
    invoice_number: str | None = None
    order_id: str | None = None
    sku_zone: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)

class StoreEvent(BaseModel):
    event_id: UUID
    store_id: str
    camera_id: str
    visitor_id: str
    event_type: EventType
    timestamp: datetime
    zone_id: str | None = None
    dwell_ms: int = 0
    is_staff: bool = False
    confidence: float
    metadata: EventMetadata = Field(default_factory=EventMetadata)

class IngestRequest(BaseModel):
    events: list[StoreEvent]