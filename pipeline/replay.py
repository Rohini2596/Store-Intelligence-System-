import argparse
import json
import time
from pathlib import Path

import requests

def chunks(items, size):
    for index in range(0, len(items), size):
        yield items[index:index + size]

def load_events(path: Path):
    events = []

    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line:
                events.append(json.loads(line))

    return events

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", default="outputs/events.jsonl")
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--delay", type=float, default=1.0)
    parser.add_argument("--speed", type=float, default=1.0)
    args = parser.parse_args()

    if args.speed <= 0:
        raise ValueError("--speed must be greater than 0")

    events = load_events(Path(args.events))
    ingest_url = f"{args.api}/events/ingest"
    sleep_seconds = args.delay / args.speed

    for batch in chunks(events, args.batch_size):
        response = requests.post(ingest_url, json={"events": batch}, timeout=15)
        print(response.status_code, response.text)
        response.raise_for_status()
        time.sleep(sleep_seconds)

if __name__ == "__main__":
    main()