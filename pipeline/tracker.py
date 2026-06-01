from dataclasses import dataclass, field
from datetime import datetime

from pipeline.zones import Point

@dataclass
class TrackState:
    visitor_id: str
    session_id: str
    last_point: Point | None = None
    active_zones: set[str] = field(default_factory=set)
    zone_entered_at: dict[str, datetime] = field(default_factory=dict)
    session_seq: int = 0

class SessionTracker:
    def __init__(self):
        self.tracks: dict[int, TrackState] = {}

    def get_or_create(self, track_id: int) -> TrackState:
        if track_id not in self.tracks:
            self.tracks[track_id] = TrackState(
                visitor_id=f"VIS_{track_id:06d}",
                session_id=f"SES_{track_id:06d}",
            )

        return self.tracks[track_id]

    def next_seq(self, state: TrackState) -> int:
        state.session_seq += 1
        return state.session_seq