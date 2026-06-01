from pipeline.emit import make_event
def test_make_event():
    event = make_event(
        camera_id="CAM3",
        visitor_id="VIS_1",
        event_type="ENTRY",
    )

    assert event["camera_id"] == "CAM3"
    assert event["visitor_id"] == "VIS_1"
    assert event["event_type"] == "ENTRY"

    assert "event_id" in event
    assert "timestamp" in event
    assert "store_id" in event