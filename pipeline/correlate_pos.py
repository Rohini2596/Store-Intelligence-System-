import argparse
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from pipeline.pos import load_invoice_transactions

def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

def load_events(path: Path) -> list[dict]:
    events = []

    if not path.exists():
        return events

    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line:
                events.append(json.loads(line))

    return events

def find_nearest_billing_session(events: list[dict], txn_ts: datetime, window_minutes: int):
    candidates = []

    for event in events:
        if event["event_type"] != "BILLING_QUEUE_JOIN":
            continue

        if event.get("is_staff"):
            continue

        event_ts = parse_ts(event["timestamp"])
        delta = abs((txn_ts - event_ts).total_seconds())

        if delta <= window_minutes * 60:
            candidates.append((delta, event))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0])
    return candidates[0][1]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", default="outputs/events.jsonl")
    parser.add_argument("--pos", default="data/pos_transactions.csv")
    parser.add_argument("--output", default="outputs/events_with_pos.jsonl")
    parser.add_argument("--window-minutes", type=int, default=10)
    args = parser.parse_args()

    events = load_events(Path(args.events))
    transactions = load_invoice_transactions(args.pos)

    correlated = []
    used_sessions = set()

    for txn in transactions:
        match = find_nearest_billing_session(events, txn.timestamp, args.window_minutes)

        if not match:
            continue

        session_id = match.get("metadata", {}).get("session_id")

        if session_id in used_sessions:
            continue

        used_sessions.add(session_id)

        queue_join_ts = parse_ts(match["timestamp"])
        queue_wait_ms = int((txn.timestamp - queue_join_ts).total_seconds() * 1000)

        if queue_wait_ms < 0:
            queue_wait_ms = 0

        correlated.append({
            "event_id": str(uuid4()),
            "store_id": match["store_id"],
            "camera_id": "CAM5",
            "visitor_id": match["visitor_id"],
            "event_type": "PURCHASE_CORRELATED",
            "timestamp": txn.timestamp.isoformat().replace("+00:00", "Z"),
            "zone_id": "BILLING_QUEUE",
            "dwell_ms": 0,
            "is_staff": False,
            "confidence": 0.75,
            "metadata": {
                "event_source": "POS",
                "session_id": session_id,
                "invoice_number": txn.invoice_number,
                "order_id": txn.order_id,
                "basket_value_inr": txn.basket_value_inr,
                "queue_wait_ms": queue_wait_ms,
            },
        })

    output = Path(args.output)
    output.parent.mkdir(exist_ok=True)

    with output.open("w", encoding="utf-8") as file:
        for event in events + correlated:
            file.write(json.dumps(event) + "\n")

    print(f"Input events: {len(events)}")
    print(f"POS transactions: {len(transactions)}")
    print(f"Correlated purchases: {len(correlated)}")
    print(f"Wrote {len(events) + len(correlated)} events to {output}")

if __name__ == "__main__":
    main()