import json

from pipeline.replay import (
    load_events,
    chunks,
)


def test_chunks():
    data = [1, 2, 3, 4, 5]

    result = list(chunks(data, 2))

    assert result == [
        [1, 2],
        [3, 4],
        [5],
    ]


def test_load_events(tmp_path):
    file = tmp_path / "events.jsonl"

    file.write_text(
        json.dumps({"id": 1}) + "\n" +
        json.dumps({"id": 2}) + "\n"
    )

    events = load_events(file)

    assert len(events) == 2
    assert events[0]["id"] == 1