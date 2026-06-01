import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pipeline.detector import PersonDetector
from pipeline.emit import make_event
from pipeline.tracker import SessionTracker
from pipeline.zones import (
    CAMERA_ZONES,
    ENTRY_LINE_X,
    center_of_box,
    crossed_vertical_line,
    inside_polygon,
)

VIDEO_CAMERA_MAP = {
    "CAM 1.mp4": "CAM1",
    "CAM 2.mp4": "CAM2",
    "CAM 3.mp4": "CAM3",
    "CAM 4.mp4": "CAM4",
    "CAM 5.mp4": "CAM5",
}

def iter_detections(result):
    boxes = result.boxes

    if boxes is None or boxes.id is None:
        return []

    xyxy = boxes.xyxy.cpu().numpy()
    ids = boxes.id.cpu().numpy().astype(int)
    confs = boxes.conf.cpu().numpy()

    return list(zip(ids, xyxy, confs))

def process_video(video_path: Path, camera_id: str, detector: PersonDetector):
    tracker = SessionTracker()
    events = []

    results = detector.track_video(str(video_path), stream=True)
    clip_start = datetime.now(timezone.utc)

    for frame_index, result in enumerate(results):
        fps = 30
        timestamp = clip_start + timedelta(seconds=frame_index / fps)

        for track_id, xyxy, confidence in iter_detections(result):
            point = center_of_box(xyxy)
            state = tracker.get_or_create(track_id)

            metadata = {
                "event_source": camera_id,
                "track_id": int(track_id),
                "session_id": state.session_id,
            }

            if camera_id == "CAM3" and state.last_point is not None:
                direction = crossed_vertical_line(state.last_point, point, ENTRY_LINE_X)

                if direction == "RIGHT":
                    metadata["session_seq"] = tracker.next_seq(state)
                    events.append(make_event(
                        camera_id=camera_id,
                        visitor_id=state.visitor_id,
                        event_type="ENTRY",
                        timestamp=timestamp,
                        confidence=float(confidence),
                        metadata=metadata.copy(),
                    ))

                if direction == "LEFT":
                    metadata["session_seq"] = tracker.next_seq(state)
                    events.append(make_event(
                        camera_id=camera_id,
                        visitor_id=state.visitor_id,
                        event_type="EXIT",
                        timestamp=timestamp,
                        confidence=float(confidence),
                        metadata=metadata.copy(),
                    ))

            for zone_id, polygon in CAMERA_ZONES.get(camera_id, {}).items():
                in_zone = inside_polygon(point, polygon)
                is_staff = camera_id == "CAM4" or zone_id == "ZONE_BACKROOM"
                visitor_id = state.visitor_id if not is_staff else f"STAFF_{track_id:06d}"

                if in_zone and zone_id not in state.active_zones:
                    state.active_zones.add(zone_id)
                    state.zone_entered_at[zone_id] = timestamp

                    metadata["session_seq"] = tracker.next_seq(state)
                    events.append(make_event(
                        camera_id=camera_id,
                        visitor_id=visitor_id,
                        event_type="ZONE_ENTER",
                        timestamp=timestamp,
                        zone_id=zone_id,
                        is_staff=is_staff,
                        confidence=float(confidence),
                        metadata=metadata.copy(),
                    ))

                if not in_zone and zone_id in state.active_zones:
                    entered_at = state.zone_entered_at.pop(zone_id, timestamp)
                    dwell_ms = int((timestamp - entered_at).total_seconds() * 1000)
                    state.active_zones.remove(zone_id)

                    metadata["session_seq"] = tracker.next_seq(state)
                    events.append(make_event(
                        camera_id=camera_id,
                        visitor_id=visitor_id,
                        event_type="ZONE_EXIT",
                        timestamp=timestamp,
                        zone_id=zone_id,
                        dwell_ms=dwell_ms,
                        is_staff=is_staff,
                        confidence=float(confidence),
                        metadata=metadata.copy(),
                    ))

                    if dwell_ms >= 30000:
                        metadata["session_seq"] = tracker.next_seq(state)
                        events.append(make_event(
                            camera_id=camera_id,
                            visitor_id=visitor_id,
                            event_type="ZONE_DWELL",
                            timestamp=timestamp,
                            zone_id=zone_id,
                            dwell_ms=dwell_ms,
                            is_staff=is_staff,
                            confidence=float(confidence),
                            metadata=metadata.copy(),
                        ))

            state.last_point = point

    return events

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--videos", default="data/raw/CCTV Footage")
    parser.add_argument("--output", default="outputs/events.jsonl")
    parser.add_argument("--model", default="yolo11n.pt")
    args = parser.parse_args()

    detector = PersonDetector(model_name=args.model)
    all_events = []

    video_dir = Path(args.videos)

    for file_name, camera_id in VIDEO_CAMERA_MAP.items():
        video_path = video_dir / file_name

        if not video_path.exists():
            print(f"Missing video: {video_path}")
            continue

        print(f"Processing {video_path} as {camera_id}")
        all_events.extend(process_video(video_path, camera_id, detector))

    output = Path(args.output)
    output.parent.mkdir(exist_ok=True)

    with output.open("w", encoding="utf-8") as file:
        for event in all_events:
            file.write(json.dumps(event) + "\n")

    print(f"Wrote {len(all_events)} events to {output}")

if __name__ == "__main__":
    main()